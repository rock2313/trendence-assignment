"""
Test script for the Workflow Engine.

This script tests:
1. The summarization workflow
2. Creating custom graphs
3. Running workflows with different conditions
"""

import asyncio
from app.core.engine import workflow_engine, GraphDefinition, NodeConfig, EdgeConfig
from app.core.state import WorkflowState
from app.core.tools import tool_registry
from app.workflows.summarization import register_summarization_workflow


# Test helper functions
def simple_add(state: WorkflowState, value: int = 1) -> WorkflowState:
    """Add a value to counter."""
    state.data["counter"] = state.data.get("counter", 0) + value
    return state


def check_counter(state: WorkflowState, threshold: int = 5) -> WorkflowState:
    """Check if counter exceeds threshold."""
    state.data["done"] = state.data.get("counter", 0) >= threshold
    return state


def finalize(state: WorkflowState) -> WorkflowState:
    """Finalize the workflow."""
    state.data["finalized"] = True
    return state


async def test_summarization_workflow():
    """Test the summarization workflow."""
    print("\n" + "=" * 60)
    print("TEST 1: Summarization Workflow")
    print("=" * 60)

    # Register the workflow
    register_summarization_workflow()

    # Sample text to summarize
    sample_text = """
    Artificial intelligence has made significant progress in recent years.
    Machine learning algorithms can now perform tasks that were once thought
    to be exclusively human. Deep learning, a subset of machine learning,
    uses neural networks with multiple layers to process data. These networks
    can recognize patterns in images, understand natural language, and even
    generate creative content. The applications of AI span across many industries
    including healthcare, finance, transportation, and entertainment. In healthcare,
    AI helps diagnose diseases and recommend treatments. In finance, it detects
    fraud and makes trading decisions. Self-driving cars use AI to navigate roads
    safely. The technology continues to evolve rapidly, bringing both opportunities
    and challenges. Ethical considerations around AI include privacy, bias, and
    job displacement. Researchers are working to make AI systems more transparent
    and fair. The future of AI holds immense potential for solving complex problems
    and improving human life.
    """

    # Run the workflow
    run = await workflow_engine.run_graph(
        graph_id="summarization_workflow",
        initial_state={"text": sample_text.strip()}
    )

    # Print results
    print(f"\n✓ Run ID: {run.run_id}")
    print(f"✓ Status: {run.status}")
    print(f"\n📊 Statistics:")
    print(f"  - Original length: {run.state.data.get('original_length')} words")
    print(f"  - Final length: {run.state.data.get('final_length')} words")
    print(f"  - Compression ratio: {run.state.data.get('compression_ratio', 0):.2%}")
    print(f"  - Refinement iterations: {run.state.data.get('refinement_iteration', 0)}")

    print(f"\n📝 Final Summary:")
    print(f"  {run.state.data.get('final_summary', 'N/A')}")

    print(f"\n📋 Execution Log ({len(run.logs)} steps):")
    for i, log in enumerate(run.logs, 1):
        status = "✗ ERROR" if log.error else "✓"
        print(f"  {i}. {status} {log.node_name} ({log.duration_ms:.2f}ms)")
        if log.error:
            print(f"     Error: {log.error}")

    assert run.status == "completed", "Workflow should complete successfully"
    assert "final_summary" in run.state.data, "Should have final summary"
    assert run.state.data["final_length"] <= 60, "Summary should be reasonably short"

    print("\n✅ Summarization workflow test PASSED")
    return run


async def test_looping_workflow():
    """Test a workflow with looping until a condition is met."""
    print("\n" + "=" * 60)
    print("TEST 2: Looping Workflow (Counter)")
    print("=" * 60)

    # Register tools
    tool_registry.register("add", simple_add)
    tool_registry.register("check", check_counter)
    tool_registry.register("finalize", finalize)

    # Create a looping workflow
    graph = GraphDefinition(
        graph_id="counter_loop",
        nodes=[
            NodeConfig(name="increment", function="add", config={"value": 1}),
            NodeConfig(name="check", function="check", config={"threshold": 5}),
            NodeConfig(name="finalize", function="finalize"),
        ],
        edges=[
            EdgeConfig(source="increment", target="check"),
            EdgeConfig(
                source="check",
                target="increment",
                condition="not state.get('done', False)"
            ),
            EdgeConfig(
                source="check",
                target="finalize",
                condition="state.get('done', False)"
            ),
        ],
        entry_point="increment",
        end_nodes=["finalize"]
    )

    workflow_engine.create_graph(graph)

    # Run the workflow
    run = await workflow_engine.run_graph(
        graph_id="counter_loop",
        initial_state={"counter": 0}
    )

    print(f"\n✓ Run ID: {run.run_id}")
    print(f"✓ Status: {run.status}")
    print(f"✓ Final counter value: {run.state.data.get('counter')}")
    print(f"✓ Finalized: {run.state.data.get('finalized')}")

    print(f"\n📋 Execution Log ({len(run.logs)} steps):")
    for i, log in enumerate(run.logs, 1):
        counter_val = log.output_state.get('counter', 'N/A')
        print(f"  {i}. {log.node_name} → counter={counter_val}")

    assert run.status == "completed", "Workflow should complete"
    assert run.state.data.get("counter") >= 5, "Counter should reach threshold"
    assert run.state.data.get("finalized") is True, "Should be finalized"

    print("\n✅ Looping workflow test PASSED")
    return run


async def test_branching_workflow():
    """Test a workflow with conditional branching."""
    print("\n" + "=" * 60)
    print("TEST 3: Branching Workflow")
    print("=" * 60)

    # Define branching functions
    def classify(state: WorkflowState) -> WorkflowState:
        value = state.data.get("value", 0)
        state.data["classification"] = "high" if value > 50 else "low"
        return state

    def handle_high(state: WorkflowState) -> WorkflowState:
        state.data["result"] = "Handled as high value"
        return state

    def handle_low(state: WorkflowState) -> WorkflowState:
        state.data["result"] = "Handled as low value"
        return state

    # Register tools
    tool_registry.register("classify", classify)
    tool_registry.register("handle_high", handle_high)
    tool_registry.register("handle_low", handle_low)

    # Create branching workflow
    graph = GraphDefinition(
        graph_id="branching_test",
        nodes=[
            NodeConfig(name="classify", function="classify"),
            NodeConfig(name="high_path", function="handle_high"),
            NodeConfig(name="low_path", function="handle_low"),
        ],
        edges=[
            EdgeConfig(
                source="classify",
                target="high_path",
                condition="state.get('classification') == 'high'"
            ),
            EdgeConfig(
                source="classify",
                target="low_path",
                condition="state.get('classification') == 'low'"
            ),
        ],
        entry_point="classify",
        end_nodes=["high_path", "low_path"]
    )

    workflow_engine.create_graph(graph)

    # Test high value path
    print("\n  Testing high value path (value=75)...")
    run1 = await workflow_engine.run_graph(
        graph_id="branching_test",
        initial_state={"value": 75}
    )

    print(f"    Classification: {run1.state.data.get('classification')}")
    print(f"    Result: {run1.state.data.get('result')}")
    assert run1.state.data.get("classification") == "high"
    assert "high value" in run1.state.data.get("result", "")

    # Test low value path
    print("\n  Testing low value path (value=25)...")
    run2 = await workflow_engine.run_graph(
        graph_id="branching_test",
        initial_state={"value": 25}
    )

    print(f"    Classification: {run2.state.data.get('classification')}")
    print(f"    Result: {run2.state.data.get('result')}")
    assert run2.state.data.get("classification") == "low"
    assert "low value" in run2.state.data.get("result", "")

    print("\n✅ Branching workflow test PASSED")


async def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("🚀 WORKFLOW ENGINE TEST SUITE")
    print("=" * 60)

    try:
        # Run all tests
        await test_summarization_workflow()
        await test_looping_workflow()
        await test_branching_workflow()

        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED!")
        print("=" * 60)
        print("\nThe workflow engine is working correctly with:")
        print("  ✓ Summarization workflow")
        print("  ✓ Looping support")
        print("  ✓ Conditional branching")
        print("  ✓ State management")
        print("  ✓ Execution logging")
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
