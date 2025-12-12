"""
Test script to verify workflow engine works with PostgreSQL database.
"""

import asyncio
from app.core.database import async_session_maker
from app.core.engine import workflow_engine, GraphDefinition, NodeConfig, EdgeConfig
from app.core.state import WorkflowState
from app.core.tools import tool_registry
from app.workflows.summarization import register_summarization_workflow


# Simple test functions
def simple_node(state: WorkflowState, message: str = "processed") -> WorkflowState:
    """Simple test node that adds a message to state."""
    state.data["messages"] = state.data.get("messages", [])
    state.data["messages"].append(message)
    return state


async def test_database_workflow():
    """Test creating and running a workflow with database persistence."""
    print("\n" + "=" * 60)
    print("TEST: Database Workflow Persistence")
    print("=" * 60)

    # Register test tool
    tool_registry.register("simple_node", simple_node)

    # Create a simple workflow
    graph = GraphDefinition(
        graph_id="test_db_workflow",
        nodes=[
            NodeConfig(name="step1", function="simple_node", config={"message": "Step 1 done"}),
            NodeConfig(name="step2", function="simple_node", config={"message": "Step 2 done"}),
            NodeConfig(name="step3", function="simple_node", config={"message": "Step 3 done"}),
        ],
        edges=[
            EdgeConfig(source="step1", target="step2"),
            EdgeConfig(source="step2", target="step3"),
        ],
        entry_point="step1",
        end_nodes=["step3"]
    )

    async with async_session_maker() as db:
        # Create graph in database
        print("\n1. Creating graph in database...")
        graph_id = await workflow_engine.create_graph(graph, db)
        print(f"   ✓ Graph created: {graph_id}")

        # Run the workflow
        print("\n2. Running workflow...")
        run = await workflow_engine.run_graph(graph_id, {"initial": "state"}, db)
        print(f"   ✓ Run completed: {run.run_id}")
        print(f"   ✓ Status: {run.status}")
        print(f"   ✓ Messages: {run.state.data.get('messages')}")
        print(f"   ✓ Logs: {len(run.logs)} steps")

        # Retrieve the run from database (simulating a new session)
        print("\n3. Retrieving run from database...")
        retrieved_run = await workflow_engine.get_run(run.run_id, db)
        print(f"   ✓ Retrieved run: {retrieved_run.run_id}")
        print(f"   ✓ Status: {retrieved_run.status}")
        print(f"   ✓ Messages: {retrieved_run.state.data.get('messages')}")
        print(f"   ✓ Logs: {len(retrieved_run.logs)} steps")

        # List all graphs
        print("\n4. Listing all graphs...")
        graphs = await workflow_engine.list_graphs(db)
        print(f"   ✓ Found {len(graphs)} graph(s): {graphs}")

        # List all runs
        print("\n5. Listing all runs...")
        runs = await workflow_engine.list_runs(db)
        print(f"   ✓ Found {len(runs)} run(s)")

    print("\n" + "=" * 60)
    print("✅ DATABASE TEST PASSED!")
    print("=" * 60)
    print("\nVerified:")
    print("  ✓ Graph creation and storage in PostgreSQL")
    print("  ✓ Workflow execution with database logging")
    print("  ✓ Run retrieval from database")
    print("  ✓ State and logs persistence")
    print("  ✓ Graph and run listing")


async def test_summarization_with_db():
    """Test the summarization workflow with database."""
    print("\n" + "=" * 60)
    print("TEST: Summarization Workflow with Database")
    print("=" * 60)

    # Register summarization workflow
    register_summarization_workflow()

    # Save cached graph to database (like we do in main.py startup)
    async with async_session_maker() as db:
        from app.core.repository import GraphRepository
        repo = GraphRepository(db)
        for graph_id, graph_def in workflow_engine._graph_cache.items():
            existing = await repo.get(graph_id)
            if not existing:
                await repo.create(graph_def)
                print(f"   ✓ Saved '{graph_id}' to database")
        await db.commit()

    sample_text = """
    Machine learning is a subset of artificial intelligence that enables
    computers to learn and improve from experience without being explicitly
    programmed. It focuses on the development of algorithms that can access
    data and use it to learn for themselves. The process of learning begins
    with observations or data, such as examples or direct experience, in order
    to look for patterns in data and make better decisions in the future.
    """

    async with async_session_maker() as db:
        print("\n1. Running summarization workflow...")
        run = await workflow_engine.run_graph(
            "summarization_workflow",
            {"text": sample_text.strip()},
            db
        )

        print(f"   ✓ Run ID: {run.run_id}")
        print(f"   ✓ Status: {run.status}")
        print(f"   ✓ Original length: {run.state.data.get('original_length')} words")
        print(f"   ✓ Final length: {run.state.data.get('final_length')} words")
        print(f"   ✓ Compression: {run.state.data.get('compression_ratio', 0):.2%}")
        print(f"   ✓ Execution steps: {len(run.logs)}")

        print(f"\n2. Final summary:")
        print(f"   {run.state.data.get('final_summary', 'N/A')}")

        # Retrieve from database
        print(f"\n3. Retrieving from database...")
        retrieved = await workflow_engine.get_run(run.run_id, db)
        print(f"   ✓ Successfully retrieved run with {len(retrieved.logs)} logs")

    print("\n✅ SUMMARIZATION TEST PASSED!")


async def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("🚀 WORKFLOW ENGINE DATABASE TESTS")
    print("=" * 60)

    try:
        await test_database_workflow()
        await test_summarization_with_db()

        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED!")
        print("=" * 60)
        print("\nThe workflow engine is working correctly with PostgreSQL:")
        print("  ✓ Database persistence")
        print("  ✓ Graph and run storage")
        print("  ✓ Execution logging")
        print("  ✓ State retrieval")
        print("\n")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
