from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Depends
from typing import Dict, Any, Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
import json

from app.core.engine import workflow_engine, GraphDefinition, NodeConfig, EdgeConfig
from app.core.state import WorkflowRun, WorkflowState
from app.core.database import get_db

router = APIRouter()


# Request/Response Models
class CreateGraphRequest(GraphDefinition):
    """Request model for creating a graph."""
    pass


class CreateGraphResponse(dict):
    """Response model for graph creation."""
    graph_id: str


class RunGraphRequest(dict):
    """Request model for running a graph."""
    graph_id: str
    initial_state: Optional[Dict[str, Any]] = None


class RunGraphResponse(dict):
    """Response model for graph execution."""
    run_id: str
    status: str
    final_state: Dict[str, Any]
    logs: List[Dict[str, Any]]
    error: Optional[str] = None


@router.post("/graph/create", response_model=dict)
async def create_graph(request: CreateGraphRequest, db: AsyncSession = Depends(get_db)):
    """
    Create a new workflow graph.

    Example request:
    {
        "nodes": [
            {"name": "start", "function": "process_input"},
            {"name": "process", "function": "do_work"},
            {"name": "end", "function": "finalize"}
        ],
        "edges": [
            {"source": "start", "target": "process"},
            {"source": "process", "target": "end"}
        ],
        "entry_point": "start",
        "end_nodes": ["end"]
    }
    """
    try:
        graph_id = await workflow_engine.create_graph(request, db)
        return {"graph_id": graph_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/graph/run", response_model=dict)
async def run_graph(
    graph_id: str,
    initial_state: Optional[Dict[str, Any]] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Run a workflow graph with an initial state.

    Parameters:
    - graph_id: The ID of the graph to run
    - initial_state: Optional initial state dictionary
    """
    try:
        run = await workflow_engine.run_graph(graph_id, initial_state, db)

        return {
            "run_id": run.run_id,
            "status": run.status,
            "final_state": run.state.data,
            "logs": [log.model_dump() for log in run.logs],
            "error": run.error
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/graph/state/{run_id}", response_model=dict)
async def get_run_state(run_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get the current state of a workflow run.

    Parameters:
    - run_id: The ID of the run to query
    """
    try:
        run = await workflow_engine.get_run(run_id, db)

        return {
            "run_id": run.run_id,
            "graph_id": run.graph_id,
            "status": run.status,
            "current_node": run.current_node,
            "state": run.state.data,
            "logs": [log.model_dump() for log in run.logs],
            "error": run.error
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/graphs", response_model=dict)
async def list_graphs(db: AsyncSession = Depends(get_db)):
    """List all created graphs."""
    graphs = await workflow_engine.list_graphs(db)
    return {"graphs": graphs}


@router.get("/runs", response_model=dict)
async def list_runs(db: AsyncSession = Depends(get_db)):
    """List all workflow runs."""
    runs = await workflow_engine.list_runs(db)
    return {"runs": runs}


@router.websocket("/ws/graph/run/{graph_id}")
async def websocket_run_graph(websocket: WebSocket, graph_id: str):
    """
    WebSocket endpoint to run a graph and stream logs in real-time.

    Connect to ws://localhost:8000/ws/graph/run/{graph_id}
    Send initial state as JSON: {"initial_state": {...}}
    """
    await websocket.accept()

    # Get a database session for this WebSocket connection
    from app.core.database import async_session_maker

    async with async_session_maker() as db:
        try:
            # Receive initial state
            data = await websocket.receive_text()
            initial_data = json.loads(data)
            initial_state = initial_data.get("initial_state", {})

            # Get graph
            graph = await workflow_engine.get_graph(graph_id, db)

            # Create run
            import uuid
            run_id = f"ws-{str(uuid.uuid4())}"
            state = WorkflowState(data=initial_state)

            run = WorkflowRun(
                run_id=run_id,
                graph_id=graph_id,
                state=state,
                status="running"
            )

            # Save run to database
            from app.core.repository import RunRepository
            repo = RunRepository(db)
            await repo.create(run)
            await db.commit()

            # Send start message
            await websocket.send_json({
                "type": "start",
                "run_id": run_id,
                "graph_id": graph_id
            })

            # Execute nodes and stream logs
            current_node_name = graph.entry_point
            visited_nodes = []
            sequence = 0

            while current_node_name:
                run.current_node = current_node_name

                # Find node
                node_config = next((n for n in graph.nodes if n.name == current_node_name), None)
                if not node_config:
                    await websocket.send_json({
                        "type": "error",
                        "error": f"Node '{current_node_name}' not found"
                    })
                    break

                # Send node start event
                await websocket.send_json({
                    "type": "node_start",
                    "node": current_node_name,
                    "state": state.data
                })

                # Execute node
                try:
                    state, log = await workflow_engine._execute_node(
                        node_config, state, run_id, db, sequence
                    )
                    run.state = state
                    run.logs.append(log)
                    sequence += 1

                    # Update run in database
                    await repo.update(run)
                    await db.commit()

                    # Send node complete event
                    await websocket.send_json({
                        "type": "node_complete",
                        "node": current_node_name,
                        "state": state.data
                    })

                except Exception as e:
                    await websocket.send_json({
                        "type": "node_error",
                        "node": current_node_name,
                        "error": str(e)
                    })
                    run.status = "failed"
                    run.error = str(e)
                    await repo.update(run)
                    await db.commit()
                    break

                visited_nodes.append(current_node_name)

                # Check if end node
                if current_node_name in graph.end_nodes:
                    break

                # Find next node
                next_node = workflow_engine._find_next_node(current_node_name, graph, state)

                # Loop detection
                if next_node and visited_nodes.count(next_node) > 100:
                    await websocket.send_json({
                        "type": "error",
                        "error": f"Infinite loop detected at node '{next_node}'"
                    })
                    run.status = "failed"
                    run.error = "Infinite loop detected"
                    await repo.update(run)
                    await db.commit()
                    break

                current_node_name = next_node

            # Send completion
            if run.status != "failed":
                run.status = "completed"
                await repo.update(run)
                await db.commit()

            await websocket.send_json({
                "type": "complete",
                "status": run.status,
                "final_state": state.data,
                "logs": [log.model_dump() for log in run.logs]
            })

        except WebSocketDisconnect:
            print(f"WebSocket disconnected for graph {graph_id}")
        except Exception as e:
            await websocket.send_json({
                "type": "error",
                "error": str(e)
            })
        finally:
            await websocket.close()
