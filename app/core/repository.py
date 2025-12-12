from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.models import GraphModel, RunModel, LogModel
from app.core.state import WorkflowRun, ExecutionLog, WorkflowState
from app.core.engine import GraphDefinition


class GraphRepository:
    """Repository for managing graphs in the database."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, graph_def: GraphDefinition) -> str:
        """Create a new graph in the database."""
        graph_model = GraphModel(
            graph_id=graph_def.graph_id,
            definition=graph_def.model_dump()
        )
        self.session.add(graph_model)
        await self.session.flush()
        return graph_model.graph_id

    async def get(self, graph_id: str) -> Optional[GraphDefinition]:
        """Get a graph by ID."""
        result = await self.session.execute(
            select(GraphModel).where(GraphModel.graph_id == graph_id)
        )
        graph_model = result.scalar_one_or_none()

        if graph_model:
            return GraphDefinition(**graph_model.definition)
        return None

    async def list_all(self) -> List[str]:
        """List all graph IDs."""
        result = await self.session.execute(select(GraphModel.graph_id))
        return [row[0] for row in result.all()]

    async def delete(self, graph_id: str) -> bool:
        """Delete a graph by ID."""
        result = await self.session.execute(
            select(GraphModel).where(GraphModel.graph_id == graph_id)
        )
        graph_model = result.scalar_one_or_none()

        if graph_model:
            await self.session.delete(graph_model)
            return True
        return False


class RunRepository:
    """Repository for managing workflow runs in the database."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, run: WorkflowRun) -> str:
        """Create a new run in the database."""
        run_model = RunModel(
            run_id=run.run_id,
            graph_id=run.graph_id,
            status=run.status,
            current_node=run.current_node,
            state_data=run.state.data,
            state_metadata=run.state.metadata,
            error=run.error
        )
        self.session.add(run_model)
        await self.session.flush()
        return run_model.run_id

    async def update(self, run: WorkflowRun) -> None:
        """Update an existing run."""
        result = await self.session.execute(
            select(RunModel).where(RunModel.run_id == run.run_id)
        )
        run_model = result.scalar_one_or_none()

        if run_model:
            run_model.status = run.status
            run_model.current_node = run.current_node
            run_model.state_data = run.state.data
            run_model.state_metadata = run.state.metadata
            run_model.error = run.error
            run_model.completed_at = run.completed_at
            await self.session.flush()

    async def get(self, run_id: str) -> Optional[WorkflowRun]:
        """Get a run by ID with all logs."""
        result = await self.session.execute(
            select(RunModel)
            .options(selectinload(RunModel.logs))
            .where(RunModel.run_id == run_id)
        )
        run_model = result.scalar_one_or_none()

        if run_model:
            return self._model_to_run(run_model)
        return None

    async def list_all(self) -> List[str]:
        """List all run IDs."""
        result = await self.session.execute(select(RunModel.run_id))
        return [row[0] for row in result.all()]

    async def add_log(self, run_id: str, log: ExecutionLog, sequence: int) -> None:
        """Add an execution log to a run."""
        log_model = LogModel(
            run_id=run_id,
            sequence=sequence,
            node_name=log.node_name,
            timestamp=log.timestamp,
            input_state=log.input_state,
            output_state=log.output_state,
            duration_ms=int(log.duration_ms),
            error=log.error
        )
        self.session.add(log_model)
        await self.session.flush()

    def _model_to_run(self, run_model: RunModel) -> WorkflowRun:
        """Convert database model to WorkflowRun."""
        state = WorkflowState(
            data=run_model.state_data,
            metadata=run_model.state_metadata
        )

        logs = [
            ExecutionLog(
                node_name=log.node_name,
                timestamp=log.timestamp,
                input_state=log.input_state,
                output_state=log.output_state,
                duration_ms=float(log.duration_ms),
                error=log.error
            )
            for log in run_model.logs
        ]

        return WorkflowRun(
            run_id=run_model.run_id,
            graph_id=run_model.graph_id,
            status=run_model.status,
            current_node=run_model.current_node,
            state=state,
            logs=logs,
            created_at=run_model.created_at,
            completed_at=run_model.completed_at,
            error=run_model.error
        )
