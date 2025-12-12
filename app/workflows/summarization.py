"""
Summarization workflow implementation.

This workflow demonstrates:
1. Splitting text into chunks
2. Generating summaries (rule-based)
3. Merging summaries
4. Refining until length condition is met
5. Looping back for further refinement
"""

from typing import Dict, Any
import re
from app.core.engine import workflow_engine, GraphDefinition, NodeConfig, EdgeConfig
from app.core.state import WorkflowState
from app.core.tools import tool_registry


# Node Functions

def split_text_into_chunks(state: WorkflowState, chunk_size: int = 100) -> WorkflowState:
    """Split input text into chunks of approximately chunk_size words."""
    text = state.data.get("text", "")
    words = text.split()

    chunks = []
    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)

    state.data["chunks"] = chunks
    state.data["chunk_count"] = len(chunks)
    state.metadata["step"] = "split"

    return state


def generate_summaries(state: WorkflowState, compression_ratio: float = 0.3) -> WorkflowState:
    """
    Generate summaries for each chunk using rule-based extraction.

    Simple rule: Extract sentences containing key terms and reduce to compression_ratio.
    """
    chunks = state.data.get("chunks", [])
    summaries = []

    # Keywords that indicate importance (simple heuristic)
    important_patterns = [
        r'\b(important|critical|essential|key|significant|main|primary)\b',
        r'\b(result|conclusion|finding|discovery)\b',
        r'\b(first|second|third|finally|lastly)\b',
    ]

    for chunk in chunks:
        sentences = re.split(r'[.!?]+', chunk)
        sentences = [s.strip() for s in sentences if s.strip()]

        # Score sentences
        scored_sentences = []
        for sentence in sentences:
            score = 0
            for pattern in important_patterns:
                score += len(re.findall(pattern, sentence, re.IGNORECASE))

            # Prefer shorter sentences (easier to read)
            score += max(0, 10 - len(sentence.split()) / 5)

            scored_sentences.append((score, sentence))

        # Sort by score and take top compression_ratio
        scored_sentences.sort(reverse=True, key=lambda x: x[0])
        num_to_keep = max(1, int(len(scored_sentences) * compression_ratio))
        summary_sentences = [s for _, s in scored_sentences[:num_to_keep]]

        summary = ". ".join(summary_sentences)
        if summary and not summary.endswith('.'):
            summary += "."

        summaries.append(summary)

    state.data["summaries"] = summaries
    state.metadata["step"] = "generate_summaries"

    return state


def merge_summaries(state: WorkflowState) -> WorkflowState:
    """Merge all chunk summaries into a single text."""
    summaries = state.data.get("summaries", [])
    merged = " ".join(summaries)

    state.data["merged_summary"] = merged
    state.data["current_summary"] = merged
    state.data["summary_length"] = len(merged.split())
    state.metadata["step"] = "merge"

    return state


def refine_summary(state: WorkflowState, target_length: int = 50) -> WorkflowState:
    """
    Refine the summary by removing redundant information and shortening.

    Simple rules:
    - Remove duplicate sentences
    - Remove filler words
    - Prioritize content-rich sentences
    """
    current = state.data.get("current_summary", "")
    sentences = re.split(r'[.!?]+', current)
    sentences = [s.strip() for s in sentences if s.strip()]

    # Remove duplicates while preserving order
    seen = set()
    unique_sentences = []
    for sentence in sentences:
        normalized = sentence.lower().strip()
        if normalized not in seen:
            seen.add(normalized)
            unique_sentences.append(sentence)

    # Remove filler words
    filler_words = ['actually', 'basically', 'really', 'very', 'quite', 'just', 'that']
    refined_sentences = []

    for sentence in unique_sentences:
        for filler in filler_words:
            sentence = re.sub(rf'\b{filler}\b', '', sentence, flags=re.IGNORECASE)

        # Clean up extra spaces
        sentence = re.sub(r'\s+', ' ', sentence).strip()
        if sentence:
            refined_sentences.append(sentence)

    # If still too long, keep only the most important sentences
    current_word_count = sum(len(s.split()) for s in refined_sentences)

    if current_word_count > target_length:
        # Sort by length (prefer informative longer sentences up to a point)
        scored = [(len(s.split()), s) for s in refined_sentences]
        scored.sort(reverse=True, key=lambda x: min(x[0], 15))  # Cap preference at 15 words

        # Take sentences until we approach target length
        selected = []
        total_words = 0
        for word_count, sentence in scored:
            if total_words + word_count <= target_length:
                selected.append(sentence)
                total_words += word_count

        refined_sentences = selected

    refined = ". ".join(refined_sentences)
    if refined and not refined.endswith('.'):
        refined += "."

    # Increment refinement iteration
    iteration = state.data.get("refinement_iteration", 0) + 1

    state.data["current_summary"] = refined
    state.data["summary_length"] = len(refined.split())
    state.data["refinement_iteration"] = iteration
    state.metadata["step"] = "refine"

    return state


def check_length_condition(state: WorkflowState, max_length: int = 50) -> WorkflowState:
    """
    Check if summary meets length requirement.
    Sets 'length_ok' flag for branching logic.
    """
    summary_length = state.data.get("summary_length", 0)
    iteration = state.data.get("refinement_iteration", 0)

    # Stop if length is acceptable OR we've refined too many times
    length_ok = summary_length <= max_length or iteration >= 5

    state.data["length_ok"] = length_ok
    state.metadata["step"] = "check_length"

    return state


def finalize_summary(state: WorkflowState) -> WorkflowState:
    """Finalize the summary and prepare output."""
    final_summary = state.data.get("current_summary", "")
    original_text = state.data.get("text", "")

    state.data["final_summary"] = final_summary
    state.data["original_length"] = len(original_text.split())
    state.data["final_length"] = len(final_summary.split())
    state.data["compression_ratio"] = (
        len(final_summary.split()) / max(1, len(original_text.split()))
    )
    state.metadata["step"] = "finalized"

    return state


# Register all tools
def register_tools():
    """Register all summarization tools."""
    tool_registry.register("split_chunks", split_text_into_chunks)
    tool_registry.register("generate_summaries", generate_summaries)
    tool_registry.register("merge_summaries", merge_summaries)
    tool_registry.register("refine_summary", refine_summary)
    tool_registry.register("check_length", check_length_condition)
    tool_registry.register("finalize", finalize_summary)


# Create the workflow graph
def create_summarization_graph() -> GraphDefinition:
    """Create the summarization workflow graph."""

    nodes = [
        NodeConfig(name="split", function="split_chunks", config={"chunk_size": 100}),
        NodeConfig(name="summarize", function="generate_summaries", config={"compression_ratio": 0.3}),
        NodeConfig(name="merge", function="merge_summaries"),
        NodeConfig(name="refine", function="refine_summary", config={"target_length": 50}),
        NodeConfig(name="check", function="check_length"),
        NodeConfig(name="finalize", function="finalize"),
    ]

    edges = [
        EdgeConfig(source="split", target="summarize"),
        EdgeConfig(source="summarize", target="merge"),
        EdgeConfig(source="merge", target="refine"),
        EdgeConfig(source="refine", target="check"),
        # Conditional edges: loop back if length not ok, else finalize
        EdgeConfig(source="check", target="refine", condition="not state.get('length_ok', False)"),
        EdgeConfig(source="check", target="finalize", condition="state.get('length_ok', False)"),
    ]

    graph = GraphDefinition(
        graph_id="summarization_workflow",
        nodes=nodes,
        edges=edges,
        entry_point="split",
        end_nodes=["finalize"]
    )

    return graph


def register_summarization_workflow():
    """Register the summarization workflow with the engine."""
    register_tools()
    graph = create_summarization_graph()
    workflow_engine.cache_graph(graph)
