from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.workflows.summarization import register_summarization_workflow
from app.core.database import init_db, close_db

app = FastAPI(
    title="Workflow Engine API",
    description="A minimal workflow/graph engine for executing agent workflows",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1", tags=["workflows"])


@app.on_event("startup")
async def startup_event():
    """Initialize workflows and database on startup."""
    # Initialize database
    await init_db()
    print("✓ Database initialized")

    # Register the summarization workflow (cached)
    register_summarization_workflow()

    # Save cached graphs to database
    from app.core.database import async_session_maker
    from app.core.engine import workflow_engine
    from app.core.repository import GraphRepository

    async with async_session_maker() as db:
        repo = GraphRepository(db)
        for graph_id, graph_def in workflow_engine._graph_cache.items():
            # Check if graph already exists in database
            existing = await repo.get(graph_id)
            if not existing:
                await repo.create(graph_def)
                print(f"✓ Saved '{graph_id}' to database")
        await db.commit()

    print("✓ Summarization workflow registered")
    print("✓ Workflow engine started")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown."""
    await close_db()
    print("✓ Database connections closed")


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Workflow Engine API",
        "version": "1.0.0",
        "endpoints": {
            "create_graph": "POST /api/v1/graph/create",
            "run_graph": "POST /api/v1/graph/run",
            "get_state": "GET /api/v1/graph/state/{run_id}",
            "list_graphs": "GET /api/v1/graphs",
            "list_runs": "GET /api/v1/runs",
            "websocket": "WS /api/v1/ws/graph/run/{graph_id}"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}
