# Workflow Engine - Agent Workflow System

A minimal yet powerful workflow/graph engine for executing agent workflows with support for nodes, edges, conditional branching, and looping. Think of it as a simplified version of LangGraph, built with FastAPI and Python.

## Features

### Core Engine Capabilities

- **Nodes**: Python functions that read and modify a shared state
- **State Management**: Pydantic-based state that flows through the workflow
- **Edges**: Define execution flow between nodes
- **Conditional Branching**: Route execution based on state conditions
- **Looping**: Support for iterative execution until conditions are met
- **Tool Registry**: Centralized registry for reusable functions
- **Async Execution**: Full async/await support for long-running tasks
- **Execution Logging**: Detailed logs of each node execution with timing
- **PostgreSQL Persistence**: All graphs and runs are stored in PostgreSQL

### API Endpoints

- `POST /api/v1/graph/create` - Create a new workflow graph
- `POST /api/v1/graph/run` - Execute a workflow graph
- `GET /api/v1/graph/state/{run_id}` - Get current state of a running workflow
- `GET /api/v1/graphs` - List all created graphs
- `GET /api/v1/runs` - List all workflow runs
- `WS /api/v1/ws/graph/run/{graph_id}` - WebSocket endpoint for streaming logs

### Example Workflow: Summarization

A complete summarization workflow demonstrating all engine features:

1. **Split** - Divide text into manageable chunks
2. **Summarize** - Generate summaries using rule-based extraction
3. **Merge** - Combine chunk summaries
4. **Refine** - Remove redundancy and shorten (with looping)
5. **Check** - Evaluate length condition (conditional branching)
6. **Finalize** - Prepare final output

## How to Run

### Option 1: Using Docker (Recommended) 🐳

This is the easiest way to get started. Docker will handle all dependencies and setup.

**Prerequisites:**
- Docker
- Docker Compose

**Quick Start:**

```bash
# Clone the repository
git clone <repository-url>
cd Trendenceassignent

# Start everything with Docker Compose
docker-compose up -d

# Check that services are running
docker-compose ps

# View logs
docker-compose logs -f app
```

That's it! The API will be available at `http://localhost:8000`

**Docker Commands:**

```bash
# Start services in detached mode
docker-compose up -d

# Stop services
docker-compose down

# Stop and remove volumes (clears database)
docker-compose down -v

# Rebuild after code changes
docker-compose up -d --build

# View logs
docker-compose logs -f app

# Execute commands in container
docker-compose exec app python init_db.py

# Restart just the app
docker-compose restart app
```

**What Docker Compose Sets Up:**
- ✅ PostgreSQL database (automatically initialized)
- ✅ FastAPI application (with auto-reload on code changes)
- ✅ Proper networking between services
- ✅ Health checks for both services
- ✅ Persistent data storage

### Option 2: Local Development Setup

**Prerequisites:**
- Python 3.9+
- PostgreSQL 12+
- pip

**Installation:**

1. Clone the repository:
```bash
git clone <repository-url>
cd Trendenceassignent
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. **Set up PostgreSQL Database:**

```bash
# Create database and user
createdb workflow_db
createuser workflow_user
psql -c "ALTER USER workflow_user WITH PASSWORD 'workflow_pass';"
psql -c "GRANT ALL PRIVILEGES ON DATABASE workflow_db TO workflow_user;"

# Optional: Set custom database URL
cp .env.example .env
# Edit .env and set your DATABASE_URL
```

4. **Initialize the database:**
```bash
python init_db.py
```

This will create all necessary tables (graphs, runs, logs).

5. **Start the Server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

### Accessing the API

- **API Root:** http://localhost:8000
- **Interactive Docs (Swagger):** http://localhost:8000/docs
- **Alternative Docs (ReDoc):** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

### Environment Variables

The application uses the following environment variable:

- `DATABASE_URL`: PostgreSQL connection string
  - Docker default: `postgresql+asyncpg://workflow_user:workflow_pass@postgres:5432/workflow_db`
  - Local default: `postgresql+asyncpg://workflow_user:workflow_pass@localhost:5432/workflow_db`

## Docker Reference Guide

### Docker Architecture

The Docker Compose setup includes two services communicating over an isolated network:

```
┌─────────────────────────────────────────┐
│   Docker Compose Network                │
│                                         │
│  ┌──────────────┐    ┌──────────────┐ │
│  │              │    │              │ │
│  │  PostgreSQL  │◄───┤  FastAPI App │ │
│  │  Container   │    │  Container   │ │
│  │              │    │              │ │
│  └──────┬───────┘    └──────┬───────┘ │
│         │                   │          │
└─────────┼───────────────────┼──────────┘
          │                   │
          │                   │
     Port 5432           Port 8000
          │                   │
          ▼                   ▼
    [Volume Storage]    [Your Browser]
```

**What's Included:**

1. **PostgreSQL Database** (postgres:15-alpine)
   - Pre-configured with workflow_user and workflow_db
   - Persistent storage with volumes
   - Health checks enabled

2. **Workflow Engine API** (FastAPI application)
   - Built from source using Dockerfile
   - Auto-initialized database on startup
   - Hot-reload enabled for development
   - Health checks monitoring

3. **Networking**
   - Internal network (workflow_network) for service communication
   - Exposed ports: 8000 (API), 5432 (PostgreSQL)

### Docker Commands Reference

**Starting and Stopping:**

```bash
# Start all services in background
docker-compose up -d

# Start with live logs
docker-compose up

# Stop all services
docker-compose down

# Stop and remove all data (fresh start)
docker-compose down -v
```

**Development Workflow:**

```bash
# Rebuild after code changes
docker-compose up -d --build

# Restart just the app (after Python code changes)
docker-compose restart app

# View real-time logs
docker-compose logs -f app

# View PostgreSQL logs
docker-compose logs -f postgres
```

**Database Operations:**

```bash
# Initialize database manually (done automatically on first startup)
docker-compose exec app python init_db.py

# Access PostgreSQL shell
docker-compose exec postgres psql -U workflow_user -d workflow_db

# Run a SQL query
docker-compose exec postgres psql -U workflow_user -d workflow_db -c "SELECT * FROM graphs;"

# Backup database
docker-compose exec postgres pg_dump -U workflow_user workflow_db > backup.sql

# Restore database
docker-compose exec -T postgres psql -U workflow_user workflow_db < backup.sql
```

**Debugging:**

```bash
# Check service status
docker-compose ps

# Check service health
docker-compose exec app curl http://localhost:8000/health

# Enter app container shell
docker-compose exec app /bin/bash

# View container resource usage
docker stats

# Inspect a specific service
docker-compose logs --tail=100 app
```

**Running Tests in Docker:**

```bash
# Run unit tests
docker-compose exec app python test_workflow.py

# Run database integration tests
docker-compose exec app python test_with_db.py

# Run tests with pytest (if installed)
docker-compose exec app pytest
```

### Docker Environment Configuration

The docker-compose.yml sets the following environment variables:

```yaml
DATABASE_URL: postgresql+asyncpg://workflow_user:workflow_pass@postgres:5432/workflow_db
```

To customize, create a `.env` file:

```bash
# .env
DATABASE_URL=postgresql+asyncpg://custom_user:custom_pass@postgres:5432/custom_db
```

### Production Deployment with Docker

For production deployment, make these changes:

**1. Update docker-compose.yml:**

```yaml
app:
  # Remove volume mount for source code
  # volumes:
  #   - ./app:/app/app

  # Use production command with multiple workers
  command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

**2. Use Secure Environment Variables:**

```bash
# Set secure passwords
export POSTGRES_PASSWORD=<secure-password>
export DATABASE_URL=postgresql+asyncpg://...
```

**3. Enable SSL/TLS with Reverse Proxy:**

```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
```

**4. Add Resource Limits:**

```yaml
app:
  deploy:
    resources:
      limits:
        cpus: '1'
        memory: 1G
      reservations:
        cpus: '0.5'
        memory: 512M
```

**5. Adjust Health Check Intervals:**

```yaml
healthcheck:
  interval: 60s
  timeout: 10s
  retries: 3
  start_period: 30s
```

### Docker Troubleshooting

**Port Already in Use:**

```bash
# Check what's using port 8000
lsof -i :8000

# Change port in docker-compose.yml
ports:
  - "8001:8000"  # Host:Container
```

**Database Connection Issues:**

```bash
# Check database is healthy
docker-compose ps postgres

# Verify database connectivity
docker-compose exec app python -c "from app.core.database import engine; import asyncio; asyncio.run(engine.connect())"

# Check logs
docker-compose logs postgres
```

**Container Won't Start:**

```bash
# View detailed error logs
docker-compose logs app

# Check for syntax errors
docker-compose config

# Rebuild from scratch
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

**Slow Performance:**

```bash
# Check resource usage
docker stats

# Increase Docker Desktop resources (if applicable)
# Docker Desktop → Settings → Resources

# Scale workers in production
command: uvicorn app.main:app --workers 4
```

### Docker Image Details

- **Base Image**: python:3.11-slim (~150MB)
- **Installed Packages**: gcc, postgresql-client, all Python dependencies
- **Approximate Size**: ~450MB (can be optimized further)
- **Build Time**: Initial ~2-3 minutes, cached rebuild ~10-30 seconds

### Monitoring with Docker

**Built-in Health Checks:**

Both services have health checks:

```bash
# Check health status
docker-compose ps

# healthy = ✓ working
# unhealthy = ✗ not responding
```

**External Monitoring Integration:**

For production, integrate with:
- **Prometheus**: Metrics collection
- **Grafana**: Visualization
- **Sentry**: Error tracking
- **Datadog**: Full-stack monitoring

Example prometheus endpoint:

```python
# Add to app/main.py
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

### Scaling with Docker

**Horizontal Scaling:**

```yaml
app:
  deploy:
    replicas: 3
  # Add load balancer
```

**With Load Balancer:**

```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - app

  app:
    deploy:
      replicas: 3
    # Don't expose port directly
```

## Usage Examples

### 1. Using the Pre-built Summarization Workflow

The summarization workflow is automatically registered on startup.

```bash
# Run the summarization workflow
curl -X POST "http://localhost:8000/api/v1/graph/run?graph_id=summarization_workflow" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Your long text here. This workflow will split it into chunks, generate summaries for each chunk, merge them together, and refine the result until it meets the length requirements. The system uses rule-based summarization with keyword extraction and sentence scoring. It can handle texts of any length and will automatically iterate to achieve the target summary length."
  }'
```

Response:
```json
{
  "run_id": "abc-123-def",
  "status": "completed",
  "final_state": {
    "text": "...",
    "final_summary": "Your long text here. This workflow will split it into chunks...",
    "original_length": 68,
    "final_length": 42,
    "compression_ratio": 0.617
  },
  "logs": [...]
}
```

### 2. Creating a Custom Workflow

```python
import requests

# Define your workflow
workflow = {
    "nodes": [
        {
            "name": "start",
            "function": "process_input",
            "config": {"param": "value"}
        },
        {
            "name": "decision",
            "function": "check_condition"
        },
        {
            "name": "path_a",
            "function": "handle_a"
        },
        {
            "name": "path_b",
            "function": "handle_b"
        },
        {
            "name": "end",
            "function": "finalize"
        }
    ],
    "edges": [
        {"source": "start", "target": "decision"},
        {
            "source": "decision",
            "target": "path_a",
            "condition": "state.get('value', 0) > 10"
        },
        {
            "source": "decision",
            "target": "path_b",
            "condition": "state.get('value', 0) <= 10"
        },
        {"source": "path_a", "target": "end"},
        {"source": "path_b", "target": "end"}
    ],
    "entry_point": "start",
    "end_nodes": ["end"]
}

# Create the graph
response = requests.post(
    "http://localhost:8000/api/v1/graph/create",
    json=workflow
)
graph_id = response.json()["graph_id"]

# Run the graph
response = requests.post(
    f"http://localhost:8000/api/v1/graph/run?graph_id={graph_id}",
    json={"value": 15, "data": "test"}
)
print(response.json())
```

### 3. Using WebSocket for Streaming

```python
import asyncio
import websockets
import json

async def stream_workflow():
    uri = "ws://localhost:8000/api/v1/ws/graph/run/summarization_workflow"

    async with websockets.connect(uri) as websocket:
        # Send initial state
        await websocket.send(json.dumps({
            "initial_state": {
                "text": "Your text here..."
            }
        }))

        # Receive streaming updates
        async for message in websocket:
            data = json.loads(message)
            print(f"Event: {data['type']}")

            if data['type'] == 'complete':
                print(f"Final: {data['final_state']}")
                break

asyncio.run(stream_workflow())
```

### 4. Checking Run Status

```bash
curl -X GET "http://localhost:8000/api/v1/graph/state/{run_id}"
```

## Project Structure

```
.
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── core/
│   │   ├── __init__.py
│   │   ├── engine.py           # Workflow engine core
│   │   ├── state.py            # State models
│   │   ├── tools.py            # Tool registry
│   │   ├── database.py         # Database configuration
│   │   ├── models.py           # SQLAlchemy models
│   │   └── repository.py       # Data access layer
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py           # API endpoints
│   └── workflows/
│       ├── __init__.py
│       └── summarization.py    # Example workflow
├── tests/
│   └── __init__.py
├── Dockerfile                  # Docker image definition
├── docker-compose.yml          # Multi-container setup
├── .dockerignore               # Docker build exclusions
├── init_db.py                  # Database initialization
├── test_workflow.py            # Unit tests
├── test_with_db.py             # Database integration tests
├── example_client.py           # API usage examples
├── requirements.txt            # Python dependencies
├── .env.example                # Environment template
└── README.md
```

## Architecture

### Workflow Engine

The core engine (`app/core/engine.py`) provides:

- **GraphDefinition**: Declarative graph structure with nodes and edges
- **WorkflowEngine**: Executes graphs with state management
- **Node Execution**: Async function execution with error handling
- **Conditional Routing**: Expression-based edge conditions
- **Loop Detection**: Prevents infinite loops (max 100 iterations per node)

### State Flow

```
Initial State → Node 1 → Node 2 → ... → Final State
                  ↓         ↓
              Update    Update
```

Each node receives the current state, processes it, and returns an updated state.

### Tool Registry

The tool registry (`app/core/tools.py`) allows:

- Registering functions by name
- Calling tools synchronously or asynchronously
- Decorators for easy registration

### Conditional Branching

Edges can have conditions evaluated against the state:

```python
EdgeConfig(
    source="check",
    target="retry",
    condition="state.get('attempts', 0) < 3"
)
```

### Looping

Loops are created by having edges that point back to previous nodes. The engine:

- Tracks visited nodes
- Prevents infinite loops (max 100 iterations)
- Supports intentional iteration until conditions are met

### Database Schema

The system uses three main tables in PostgreSQL:

**graphs** table:
- `graph_id` (primary key): Unique identifier for each graph
- `definition` (JSON): Complete graph definition including nodes and edges
- `created_at`, `updated_at`: Timestamps

**runs** table:
- `run_id` (primary key): Unique identifier for each workflow execution
- `graph_id` (foreign key): References the graph being executed
- `status`: Current status (running, completed, failed)
- `current_node`: Currently executing node
- `state_data`, `state_metadata` (JSON): Current workflow state
- `error`: Error message if failed
- `created_at`, `completed_at`: Timestamps

**logs** table:
- `log_id` (primary key): Auto-incrementing log entry ID
- `run_id` (foreign key): References the workflow run
- `sequence`: Order of execution within the run
- `node_name`: Name of the executed node
- `input_state`, `output_state` (JSON): State before and after execution
- `duration_ms`: Execution time in milliseconds
- `error`: Error message if node failed
- `timestamp`: When the node was executed

## What This Engine Supports

✅ **Nodes** - Python functions with state input/output
✅ **Edges** - Define execution flow
✅ **Conditional Branching** - Route based on state conditions
✅ **Looping** - Iterate until conditions are met
✅ **Async Execution** - Full async/await support
✅ **Tool Registry** - Centralized function management
✅ **Execution Logging** - Detailed execution traces with database storage
✅ **WebSocket Streaming** - Real-time log streaming
✅ **PostgreSQL Persistence** - All graphs, runs, and logs stored in database
✅ **Error Handling** - Graceful error capture and reporting

## What Could Be Improved With More Time

### Scalability & Advanced Features

- **Distributed Execution**: Add support for distributed task execution
  - Celery/Redis for background task processing
  - Scale horizontally across multiple workers
  - Queue-based execution for long-running workflows

- **Connection Pooling**: Optimize database connections
  - PgBouncer for connection pooling
  - Better handling of concurrent requests

### Enhanced Workflow Features

- **Parallel Execution**: Execute multiple nodes concurrently
  - Define node dependencies
  - Fan-out/fan-in patterns
  - Parallel branch execution

- **Subgraphs**: Support nested workflows
  - Reusable workflow components
  - Modular graph composition

- **Dynamic Graph Modification**: Modify graphs during execution
  - Add/remove nodes based on runtime conditions
  - Dynamic edge creation

### Developer Experience

- **Visual Graph Editor**: Web UI for creating and editing workflows
  - Drag-and-drop node editor
  - Real-time execution visualization
  - Interactive debugging

- **Better Validation**: Schema validation for node inputs/outputs
  - Type checking for state transitions
  - Contract validation between nodes

- **Testing Framework**: Built-in testing utilities
  - Mock nodes for testing
  - Workflow simulation
  - State assertion helpers

### Monitoring & Observability

- **Metrics & Monitoring**: Integration with Prometheus/Grafana
  - Execution time metrics
  - Success/failure rates
  - State size tracking

- **Debugging Tools**: Enhanced debugging capabilities
  - Breakpoints in workflow execution
  - State inspection at any point
  - Replay failed executions

### Security & Reliability

- **Sandboxing**: Secure execution environment for node code
  - Resource limits (CPU, memory, time)
  - Restricted function execution

- **State Validation**: Pydantic models for node inputs/outputs
  - Automatic validation
  - Type safety

- **Retry Mechanisms**: Automatic retry with exponential backoff
  - Configurable retry policies
  - Dead letter queues

### Advanced Features

- **Event-Driven Triggers**: Start workflows from external events
  - Webhooks
  - Message queues (RabbitMQ, Kafka)
  - Scheduled executions (cron-like)

- **Human-in-the-Loop**: Pause for human approval/input
  - Approval nodes
  - Manual data entry
  - Review and edit state

- **Versioning**: Graph version management
  - Track graph changes over time
  - Roll back to previous versions
  - A/B testing different workflows

## Testing

Run the test script to verify the system:

```bash
python test_workflow.py
```

This will:
1. Start the API server (ensure it's running)
2. Test graph creation
3. Test workflow execution
4. Test state retrieval
5. Test the summarization workflow

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
