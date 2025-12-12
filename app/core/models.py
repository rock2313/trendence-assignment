from sqlalchemy import Column, String, Text, DateTime, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


def generate_uuid():
    """Generate a UUID string."""
    return str(uuid.uuid4())


class GraphModel(Base):
    """Database model for workflow graphs."""
    __tablename__ = "graphs"

    graph_id = Column(String(36), primary_key=True, default=generate_uuid)
    definition = Column(JSON, nullable=False)  # Store the complete GraphDefinition as JSON
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationship to runs
    runs = relationship("RunModel", back_populates="graph", cascade="all, delete-orphan")


class RunModel(Base):
    """Database model for workflow runs."""
    __tablename__ = "runs"

    run_id = Column(String(36), primary_key=True, default=generate_uuid)
    graph_id = Column(String(36), ForeignKey("graphs.graph_id"), nullable=False)
    status = Column(String(20), nullable=False, default="running")  # running, completed, failed
    current_node = Column(String(100), nullable=True)
    state_data = Column(JSON, nullable=False)  # Current state data
    state_metadata = Column(JSON, nullable=False)  # State metadata
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    # Relationship to graph and logs
    graph = relationship("GraphModel", back_populates="runs")
    logs = relationship("LogModel", back_populates="run", cascade="all, delete-orphan", order_by="LogModel.sequence")


class LogModel(Base):
    """Database model for execution logs."""
    __tablename__ = "logs"

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(36), ForeignKey("runs.run_id"), nullable=False)
    sequence = Column(Integer, nullable=False)  # Order of execution
    node_name = Column(String(100), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    input_state = Column(JSON, nullable=False)
    output_state = Column(JSON, nullable=False)
    duration_ms = Column(Integer, nullable=False)
    error = Column(Text, nullable=True)

    # Relationship to run
    run = relationship("RunModel", back_populates="logs")
