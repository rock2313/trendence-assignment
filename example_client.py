"""
Example client for the Workflow Engine API.

This demonstrates how to use the REST API to:
1. Create custom workflows
2. Run workflows
3. Check workflow status
"""

import requests
import time
import json


API_BASE = "http://localhost:8000/api/v1"


def test_summarization_api():
    """Test the pre-built summarization workflow via API."""
    print("\n" + "=" * 60)
    print("API Example 1: Summarization Workflow")
    print("=" * 60)

    sample_text = """
    Climate change is one of the most pressing challenges facing humanity today.
    Rising global temperatures are causing ice caps to melt, sea levels to rise,
    and weather patterns to become more extreme. Scientists agree that human
    activities, particularly the burning of fossil fuels, are the primary drivers
    of this change. The effects are already being felt around the world, with
    more frequent hurricanes, droughts, and wildfires. Addressing climate change
    requires global cooperation and immediate action. Renewable energy sources
    like solar and wind power offer promising alternatives to fossil fuels.
    Many countries have committed to reducing their carbon emissions, but more
    needs to be done. Individual actions, while important, must be complemented
    by systemic changes in how we produce and consume energy. The transition to
    a sustainable future will require innovation, investment, and political will.
    """

    # Run the workflow
    response = requests.post(
        f"{API_BASE}/graph/run",
        params={"graph_id": "summarization_workflow"},
        json={"text": sample_text.strip()}
    )

    if response.status_code == 200:
        result = response.json()
        print(f"\n✓ Run ID: {result['run_id']}")
        print(f"✓ Status: {result['status']}")
        print(f"\n📊 Results:")
        print(f"  Original length: {result['final_state'].get('original_length')} words")
        print(f"  Final length: {result['final_state'].get('final_length')} words")
        print(f"  Compression: {result['final_state'].get('compression_ratio', 0):.2%}")
        print(f"\n📝 Summary:")
        print(f"  {result['final_state'].get('final_summary')}")
        print(f"\n✅ Summarization completed successfully!")
        return result
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        return None


def test_custom_workflow_api():
    """Test creating and running a custom workflow via API."""
    print("\n" + "=" * 60)
    print("API Example 2: Custom Workflow")
    print("=" * 60)

    # First, we need to create a simple workflow
    # Note: The functions must be registered in the tool registry
    workflow = {
        "nodes": [
            {"name": "start", "function": "split_chunks", "config": {"chunk_size": 50}},
            {"name": "end", "function": "merge_summaries"}
        ],
        "edges": [
            {"source": "start", "target": "end"}
        ],
        "entry_point": "start",
        "end_nodes": ["end"]
    }

    # Create the workflow
    print("\n📝 Creating custom workflow...")
    response = requests.post(
        f"{API_BASE}/graph/create",
        json=workflow
    )

    if response.status_code == 200:
        result = response.json()
        graph_id = result["graph_id"]
        print(f"✓ Created graph: {graph_id}")

        # Run the workflow
        print(f"\n▶️  Running workflow...")
        run_response = requests.post(
            f"{API_BASE}/graph/run",
            params={"graph_id": graph_id},
            json={"text": "This is a test workflow. It will split this text into chunks."}
        )

        if run_response.status_code == 200:
            run_result = run_response.json()
            print(f"✓ Run ID: {run_result['run_id']}")
            print(f"✓ Status: {run_result['status']}")
            print(f"✓ Chunks created: {run_result['final_state'].get('chunk_count', 0)}")
            print(f"\n✅ Custom workflow completed successfully!")
            return run_result
        else:
            print(f"❌ Run Error: {run_response.status_code}")
            print(run_response.text)
    else:
        print(f"❌ Create Error: {response.status_code}")
        print(response.text)

    return None


def test_state_query_api():
    """Test querying workflow state via API."""
    print("\n" + "=" * 60)
    print("API Example 3: Query Workflow State")
    print("=" * 60)

    # First run a workflow to get a run_id
    response = requests.post(
        f"{API_BASE}/graph/run",
        params={"graph_id": "summarization_workflow"},
        json={"text": "Short test text for state query."}
    )

    if response.status_code == 200:
        result = response.json()
        run_id = result["run_id"]

        # Query the state
        print(f"\n🔍 Querying state for run: {run_id}")
        state_response = requests.get(f"{API_BASE}/graph/state/{run_id}")

        if state_response.status_code == 200:
            state = state_response.json()
            print(f"\n✓ Status: {state['status']}")
            print(f"✓ Graph ID: {state['graph_id']}")
            print(f"✓ Current Node: {state['current_node']}")
            print(f"✓ Execution Steps: {len(state['logs'])}")
            print(f"\n📊 State Data Keys: {list(state['state'].keys())}")
            print(f"\n✅ State query completed successfully!")
            return state
        else:
            print(f"❌ State Query Error: {state_response.status_code}")
            print(state_response.text)
    else:
        print(f"❌ Run Error: {response.status_code}")
        print(response.text)

    return None


def test_list_graphs_api():
    """Test listing all graphs via API."""
    print("\n" + "=" * 60)
    print("API Example 4: List Graphs")
    print("=" * 60)

    response = requests.get(f"{API_BASE}/graphs")

    if response.status_code == 200:
        result = response.json()
        graphs = result.get("graphs", [])
        print(f"\n📋 Found {len(graphs)} graph(s):")
        for graph_id in graphs:
            print(f"  - {graph_id}")
        print(f"\n✅ List graphs completed successfully!")
        return result
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)

    return None


def main():
    """Run all API examples."""
    print("\n" + "=" * 60)
    print("🌐 WORKFLOW ENGINE API EXAMPLES")
    print("=" * 60)
    print("\nMake sure the API server is running:")
    print("  uvicorn app.main:app --reload")
    print("\n")

    # Check if server is running
    try:
        health = requests.get("http://localhost:8000/health", timeout=2)
        if health.status_code != 200:
            print("❌ Server is not responding correctly")
            return 1
    except requests.exceptions.RequestException:
        print("❌ Cannot connect to server at http://localhost:8000")
        print("Please start the server first:")
        print("  uvicorn app.main:app --reload")
        return 1

    print("✓ Server is running\n")

    try:
        # Run examples
        test_summarization_api()
        time.sleep(0.5)

        test_custom_workflow_api()
        time.sleep(0.5)

        test_state_query_api()
        time.sleep(0.5)

        test_list_graphs_api()

        print("\n" + "=" * 60)
        print("✅ ALL API EXAMPLES COMPLETED!")
        print("=" * 60)
        print("\nYou can now:")
        print("  1. Visit http://localhost:8000/docs for interactive API docs")
        print("  2. Create your own workflows using the API")
        print("  3. Integrate the workflow engine into your applications")
        print("\n")

    except Exception as e:
        print(f"\n❌ Example failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
