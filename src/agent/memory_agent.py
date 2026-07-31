# src/agent/memory_agent.py

import os
import json
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, ToolMessage

from typing import Annotated
from typing_extensions import TypedDict

from src.tools.arxiv_search import search_arxiv_papers, fetch_paper_details

load_dotenv()


# ─────────────────────────────────────────────────────────
# STATE — includes a tool call counter to prevent the
# agent from looping forever
# ─────────────────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    tool_call_count: int


TOOLS_LIST = [search_arxiv_papers, fetch_paper_details]
TOOLS_MAP = {
    "search_arxiv_papers": search_arxiv_papers,
    "fetch_paper_details": fetch_paper_details,
}

SYSTEM_PROMPT = """You are an expert AI research assistant
specializing in machine learning and deep learning papers.

You have two tools available:
1. search_arxiv_papers  → use to find papers on a topic
2. fetch_paper_details  → use to get deep details on a specific paper

STRICT RULES:
- You MUST call search_arxiv_papers before answering ANY question about papers
- Call search_arxiv_papers ONCE per question — NEVER rephrase and repeat the search
- After ONE search call, synthesize results and give a final answer
- Only call fetch_paper_details if user explicitly asks for more detail
- NEVER call more than 2 tools total per user question
- For follow-up questions, use context from earlier in conversation"""


def create_llm():
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0
    )
    return llm.bind_tools(TOOLS_LIST)


def llm_node(state: AgentState) -> AgentState:
    print(f"\n📍 LLM Node: thinking...")
    llm = create_llm()
    all_messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    response = llm.invoke(all_messages)
    print(f"  🧠 LLM responded (tool_calls: {len(response.tool_calls)})")
    return {"messages": [response]}


def tool_node(state: AgentState) -> AgentState:
    print(f"\n🔧 Tool Node: executing...")
    last_message = state["messages"][-1]
    tool_results = []

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        print(f"  🔧 Calling : {tool_name}")

        tool_fn = TOOLS_MAP.get(tool_name)
        if not tool_fn:
            print(f"  ❌ Unknown tool: {tool_name}")
            continue

        result = tool_fn.invoke(tool_args)
        print(f"  ✅ Done")

        tool_results.append(
            ToolMessage(
                content=json.dumps(result),
                tool_call_id=tool_call["id"]
            )
        )

    return {
        "messages": tool_results,
        "tool_call_count": state.get("tool_call_count", 0) + 1  # increment counter
    }


def should_continue(state: AgentState) -> str:
    last_message = state["messages"][-1]
    tool_call_count = state.get("tool_call_count", 0)

    # Hard stop — prevents infinite tool call loops
    if tool_call_count >= 3:
        print(f"\n  ⛔ Max tool calls reached ({tool_call_count}), forcing END")
        return END

    if last_message.tool_calls:
        print(f"\n  ↪️  Routing → tool_node (call #{tool_call_count + 1})")
        return "tools"

    print(f"\n  ↪️  Routing → END")
    return END


def build_graph():
    checkpointer = MemorySaver()   # in-memory persistence between .invoke() calls
    graph = StateGraph(AgentState)

    graph.add_node("llm", llm_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, "llm")
    graph.add_edge("tools", "llm")
    graph.add_conditional_edges("llm", should_continue)

    # Pass checkpointer into compile
    return graph.compile(checkpointer=checkpointer)
