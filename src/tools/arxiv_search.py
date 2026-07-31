# src/tools/arxiv_search.py

import re
import socket
import arxiv
from langchain_core.tools import tool
from typing import List

# -------------------------------------------------------
# NETWORK TIMEOUT SAFEGUARD
#
# The `arxiv` package (via requests/urllib3) does NOT set a
# default socket timeout. On a network where a proxy/firewall
# silently drops packets instead of refusing the connection,
# this means client.results() can hang indefinitely with no
# error and no feedback.
#
# Setting a process-wide default timeout means any stalled
# connection raises socket.timeout after N seconds instead of
# hanging forever. 15s is generous for a normal connection but
# still much better than an infinite hang.
# -------------------------------------------------------
socket.setdefaulttimeout(15)

# -------------------------------------------------------
# TOOL 1: search_arxiv_papers
#
# Purpose: Cast a WIDE, SHALLOW net.
#          Search by topic, return multiple papers
#          with truncated summaries (saves tokens).
#
# The @tool decorator tells LangGraph this function is
# available for the LLM to call.
#
# The docstring is NOT just for humans — the LLM reads
# it to decide WHEN and HOW to use this tool.
# -------------------------------------------------------


@tool
def search_arxiv_papers(query: str, max_results: int = 5) -> List[dict]:
    """
    Search ArXiv for academic papers on a given topic.
    Use this tool when you need to find research papers
    about a specific subject, concept, or technique.
    Call this tool ONCE per user question — never rephrase and repeat.

    Args:
        query: The search query string (e.g. 'LoRA finetuning vision transformers')
        max_results: Number of papers to return (default 5, max 10)

    Returns:
        List of papers with title, authors, summary, URL, PDF link, and GitHub links
    """
    max_results = min(max_results, 10)

    search = arxiv.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.Relevance
    )

    client = arxiv.Client()
    results = []

    try:
        paper_iter = list(client.results(search))
    except socket.timeout:
        raise RuntimeError(
            "Timed out reaching export.arxiv.org after 15s. "
            "This usually means a proxy/firewall is silently blocking the "
            "connection. Check your network/proxy settings (see "
            "RUN_AND_TEST.md, Section 5)."
        )
    except Exception as exc:
        raise RuntimeError(f"ArXiv API request failed: {exc}")

    for paper in paper_iter:
        # Extract GitHub links from abstract
        # ArXiv has no structured code field — authors paste links in the text
        github_links = re.findall(
            r'https?://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',
            paper.summary
        )
        # Deduplicate while preserving order
        seen, unique_github_links = set(), []
        for link in github_links:
            if link not in seen:
                seen.add(link)
                unique_github_links.append(link)

        results.append({
            "title": paper.title,
            "authors": [author.name for author in paper.authors[:3]],
            "published": paper.published.strftime("%Y-%m-%d"),
            "summary": paper.summary[:500],  # truncated — saves LLM tokens
            "url": paper.entry_id,
            "pdf_url": paper.pdf_url,
            "github_links": unique_github_links if unique_github_links else None
        })

    return results


# -------------------------------------------------------
# TOOL 2: fetch_paper_details
#
# Purpose: Go NARROW and DEEP on one specific paper.
#          Fetch by exact ID, return full abstract.
#
# Design pattern: search() first to find candidates,
# then fetch() for the one that looks most promising.
# This is called "retrieve then rerank".
# -------------------------------------------------------


@tool
def fetch_paper_details(arxiv_id: str) -> dict:
    """
    Fetch detailed information about a specific ArXiv paper using its ID.
    Use this when you need deeper information about one specific paper.

    Args:
        arxiv_id: The ArXiv paper ID (e.g. '2301.12345') or
                  full URL (e.g. 'http://arxiv.org/abs/2301.12345v1')

    Returns:
        Detailed paper info including full abstract, all authors, categories
    """
    # Handle both full URLs and bare IDs
    if "arxiv.org" in arxiv_id:
        arxiv_id = arxiv_id.split("/abs/")[-1]
        arxiv_id = arxiv_id.split("v")[0]

    search = arxiv.Search(id_list=[arxiv_id])
    client = arxiv.Client()

    try:
        results = list(client.results(search))
    except socket.timeout:
        return {
            "error": (
                "Timed out reaching export.arxiv.org after 15s. "
                "This usually means a proxy/firewall is silently blocking "
                "the connection. Check your network/proxy settings (see "
                "RUN_AND_TEST.md, Section 5)."
            )
        }
    except Exception as exc:
        return {"error": f"ArXiv API request failed: {exc}"}

    if not results:
        return {"error": f"No paper found with ID: {arxiv_id}"}

    paper = results[0]
    return {
        "title": paper.title,
        "authors": [author.name for author in paper.authors],  # ALL authors
        "published": paper.published.strftime("%Y-%m-%d"),
        "updated": paper.updated.strftime("%Y-%m-%d"),
        "summary": paper.summary,   # FULL abstract — no truncation
        "categories": paper.categories,
        "url": paper.entry_id,
        "pdf_url": paper.pdf_url,
    }
