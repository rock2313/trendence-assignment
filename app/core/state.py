from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from datetime import datetime


class WorkflowState(BaseModel):
    """Base state that flows through the workflow."""
    data: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class ExecutionLog(BaseModel):
    """Log entry for a single node execution."""
    node_name: str
    timestamp: datetime = Field(default_factory=datetime.now)
    input_state: Dict[str, Any]
    output_state: Dict[str, Any]
    duration_ms: float
    error: Optional[str] = None


class WorkflowRun(BaseModel):
    """Represents a single execution of a workflow."""
    run_id: str
    graph_id: str
    status: str = "running"  # running, completed, failed
    current_node: Optional[str] = None
    state: WorkflowState
    logs: List[ExecutionLog] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
