"""
Smoke tests for src/agent/memory_agent.py

build_graph() only constructs the LangGraph StateGraph — it does not call
the LLM — so this test does NOT require a GROQ_API_KEY and is safe to run
in CI / Docker build checks.

For a real end-to-end conversational test (which DOES call the LLM and
therefore needs GROQ_API_KEY set), see the "Full agent run" section in
README / RUN_AND_TEST.md.
"""
from src.agent.memory_agent import build_graph


def test_build_graph_compiles():
    graph = build_graph()
    assert graph is not None
    # Compiled LangGraph objects expose .invoke and .stream
    assert hasattr(graph, "invoke")
    assert hasattr(graph, "stream")
