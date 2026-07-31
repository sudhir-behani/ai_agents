"""
Tests that the Groq LLM API itself is reachable and responding correctly.

Unlike tests/test_tools.py (ArXiv, no key needed), these require a real
GROQ_API_KEY. If none is set, they're skipped automatically rather than
failing the whole suite — so `pytest tests/` still works out of the box
right after `pip install -r requirements.txt`, before you've added a key.

Run with: pytest tests/test_groq_api.py -v
"""
import os
import pytest

pytestmark = pytest.mark.skipif(
    not os.getenv("GROQ_API_KEY")
    or os.getenv("GROQ_API_KEY") == "your_groq_api_key_here",
    reason="GROQ_API_KEY not set — add a real key to .env to run this test",
)


def test_groq_key_returns_response():
    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0,
        timeout=15,
    )
    response = llm.invoke([HumanMessage(content="Reply with exactly: OK")])

    assert response is not None
    assert isinstance(response.content, str)
    assert len(response.content) > 0


def test_agent_full_roundtrip():
    """
    End-to-end: build_graph() -> invoke with a real question -> the LLM
    node decides to call search_arxiv_papers -> tool runs -> LLM answers.
    Exercises ArXiv + Groq + LangGraph together in one test.
    """
    from langchain_core.messages import HumanMessage
    from src.agent.memory_agent import build_graph

    agent = build_graph()
    config = {"configurable": {"thread_id": "pytest-roundtrip"}}

    final_state = None
    for state in agent.stream(
        {"messages": [HumanMessage(content="What is LoRA finetuning?")]},
        config=config,
        stream_mode="values",
    ):
        final_state = state

    assert final_state is not None
    answer = final_state["messages"][-1].content
    assert isinstance(answer, str)
    assert len(answer) > 0
