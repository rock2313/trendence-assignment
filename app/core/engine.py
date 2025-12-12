import asyncio
import uuid
from typing import Callable, Dict, Any, Optional, List, Union
from datetime import datetime
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.state import WorkflowState, ExecutionLog, WorkflowRun
from app.core.tools import tool_registry


class NodeConfig(BaseModel):
    """Configuration for a workflow node."""
    name: str
    function: str  # Name of the function/tool to execute
    config: Dict[str, Any] = Field(default_factory=dict)


class EdgeConfig(BaseModel):
    """Configuration for a workflow edge."""
    source: str
    target: str
    condition: Optional[str] = None  # Python expression to evaluate for conditional routing


class GraphDefinition(BaseModel):
    """Complete graph definition."""
    graph_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    nodes: List[NodeConfig]
    edges: List[EdgeConfig]
    entry_point: str
    end_nodes: List[str] = Field(default_factory=list)


class WorkflowEngine:
    """Core workflow execution engine with database persistence."""

    def __init__(self):
        self.node_functions: Dict[str, Callable] = {}
        # Cache for in-memory graph storage (for startup workflows)
        self._graph_cache: Dict[str, GraphDefinition] = {}

    def register_node_function(self, name: str, func: Callable):
        """Register a node function."""
        self.node_functions[name] = func

    def cache_graph(self, graph_def: GraphDefinition):
        """Cache a graph definition in memory (for startup workflows like summarization)."""
        self._graph_cache[graph_def.graph_id] = graph_def

    async def create_graph(self, graph_def: GraphDefinition, db: AsyncSession) -> str:
        """Create and store a graph definition in the database."""
        from app.core.repository import GraphRepository
        repo = GraphRepository(db)
        graph_id = await repo.create(graph_def)
        await db.commit()
        return graph_id

    async def get_graph(self, graph_id: str, db: Optional[AsyncSession] = None) -> GraphDefinition:
        """Retrieve a graph definition from database or cache."""
        # Check cache first (for startup workflows)
        if graph_id in self._graph_cache:
            return self._graph_cache[graph_id]

        # Otherwise fetch from database
        if db is None:
            raise ValueError("Database session required for non-cached graphs")

        from app.core.repository import GraphRepository
        repo = GraphRepository(db)
        graph = await repo.get(graph_id)

        if graph is None:
            raise ValueError(f"Graph '{graph_id}' not found")

        return graph

    def _evaluate_condition(self, condition: str, state: WorkflowState) -> bool:
        """Evaluate a condition expression against the current state."""
        if not condition:
            return True

        try:
            # Create a safe evaluation context with state data
            context = {"state": state.data, "metadata": state.metadata}
            return eval(condition, {"__builtins__": {}}, context)
        except Exception as e:
            print(f"Error evaluating condition '{condition}': {e}")
            return False

    def _find_next_node(
        self,
        current_node: str,
        graph: GraphDefinition,
        state: WorkflowState
    ) -> Optional[str]:
        """Find the next node to execute based on edges and conditions."""
        # Find all outgoing edges from current node
        outgoing_edges = [e for e in graph.edges if e.source == current_node]

        if not outgoing_edges:
            return None

        # Evaluate conditions and find the first matching edge
        for edge in outgoing_edges:
            if self._evaluate_condition(edge.condition, state):
                return edge.target

        return None

    async def _execute_node(
        self,
        node: NodeConfig,
        state: WorkflowState,
        run_id: str,
        db: Optional[AsyncSession] = None,
        sequence: int = 0
    ) -> tuple[WorkflowState, ExecutionLog]:
        """Execute a single node and return the updated state and log."""
        start_time = datetime.now()
        input_state = state.model_copy(deep=True)

        try:
            # Get the node function
            if node.function in self.node_functions:
                func = self.node_functions[node.function]
            else:
                # Try to get from tool registry
                func = tool_registry.get(node.function)

            # Execute the function
            if asyncio.iscoroutinefunction(func):
                result = await func(state, **node.config)
            else:
                result = func(state, **node.config)

            # Update state with result
            if isinstance(result, WorkflowState):
                output_state = result
            elif isinstance(result, dict):
                state.data.update(result)
                output_state = state
            else:
                output_state = state

            # Create execution log
            end_time = datetime.now()
            duration_ms = (end_time - start_time).total_seconds() * 1000

            log = ExecutionLog(
                node_name=node.name,
                timestamp=start_time,
                input_state=input_state.data,
                output_state=output_state.data,
                duration_ms=duration_ms
            )

            # Save log to database if session provided
            if db is not None:
                from app.core.repository import RunRepository
                repo = RunRepository(db)
                await repo.add_log(run_id, log, sequence)
                await db.commit()

            return output_state, log

        except Exception as e:
            end_time = datetime.now()
            duration_ms = (end_time - start_time).total_seconds() * 1000

            log = ExecutionLog(
                node_name=node.name,
                timestamp=start_time,
                input_state=input_state.data,
                output_state=state.data,
                duration_ms=duration_ms,
                error=str(e)
            )

            # Save error log to database if session provided
            if db is not None:
                from app.core.repository import RunRepository
                repo = RunRepository(db)
                await repo.add_log(run_id, log, sequence)
                await db.commit()

            raise

    async def run_graph(
        self,
        graph_id: str,
        initial_state: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None
    ) -> WorkflowRun:
        """Execute a graph and return the final run result."""
        graph = await self.get_graph(graph_id, db)

        # Create a new run
        run_id = str(uuid.uuid4())
        state = WorkflowState(data=initial_state or {})

        run = WorkflowRun(
            run_id=run_id,
            graph_id=graph_id,
            state=state,
            status="running"
        )

        # Save initial run to database
        if db is not None:
            from app.core.repository import RunRepository
            repo = RunRepository(db)
            await repo.create(run)
            await db.commit()

        try:
            # Start from entry point
            current_node_name = graph.entry_point
            visited_nodes = []  # Track for loop detection
            sequence = 0

            while current_node_name:
                # Update current node in run
                run.current_node = current_node_name

                # Find node configuration
                node_config = next((n for n in graph.nodes if n.name == current_node_name), None)
                if not node_config:
                    raise ValueError(f"Node '{current_node_name}' not found in graph")

                # Execute the node
                state, log = await self._execute_node(node_config, state, run_id, db, sequence)
                run.state = state
                run.logs.append(log)
                sequence += 1

                # Update run in database
                if db is not None:
                    from app.core.repository import RunRepository
                    repo = RunRepository(db)
                    await repo.update(run)
                    await db.commit()

                # Track visited nodes for loop detection
                visited_nodes.append(current_node_name)

                # Check if we've reached an end node
                if current_node_name in graph.end_nodes:
                    break

                # Find next node
                next_node = self._find_next_node(current_node_name, graph, state)

                # Handle loops: allow revisiting nodes (for intentional loops)
                # but prevent infinite loops by checking iteration count
                node_visit_count = visited_nodes.count(next_node) if next_node else 0
                if node_visit_count > 100:  # Max 100 iterations per node
                    raise RuntimeError(f"Possible infinite loop detected at node '{next_node}'")

                current_node_name = next_node

            # Mark run as completed
            run.status = "completed"
            run.completed_at = datetime.now()

            # Update final status in database
            if db is not None:
                from app.core.repository import RunRepository
                repo = RunRepository(db)
                await repo.update(run)
                await db.commit()

        except Exception as e:
            run.status = "failed"
            run.error = str(e)
            run.completed_at = datetime.now()

            # Update error status in database
            if db is not None:
                from app.core.repository import RunRepository
                repo = RunRepository(db)
                await repo.update(run)
                await db.commit()

            raise

        return run

    async def get_run(self, run_id: str, db: AsyncSession) -> WorkflowRun:
        """Get a workflow run by ID from database."""
        from app.core.repository import RunRepository
        repo = RunRepository(db)
        run = await repo.get(run_id)

        if run is None:
            raise ValueError(f"Run '{run_id}' not found")

        return run

    async def list_graphs(self, db: AsyncSession) -> List[str]:
        """List all graph IDs from database."""
        from app.core.repository import GraphRepository
        repo = GraphRepository(db)
        # Include cached graphs
        cached = list(self._graph_cache.keys())
        db_graphs = await repo.list_all()
        return list(set(cached + db_graphs))

    async def list_runs(self, db: AsyncSession) -> List[str]:
        """List all run IDs from database."""
        from app.core.repository import RunRepository
        repo = RunRepository(db)
        return await repo.list_all()


# Global engine instance
workflow_engine = WorkflowEngine()
