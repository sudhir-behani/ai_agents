"""
Tests for src/tools/arxiv_search.py

These hit the real, free, public ArXiv API — no GROQ_API_KEY needed.
Run with: pytest tests/test_tools.py -v
"""
import pytest
from src.tools.arxiv_search import search_arxiv_papers, fetch_paper_details


def test_search_arxiv_papers_returns_results():
    results = search_arxiv_papers.invoke({
        "query": "LoRA finetuning",
        "max_results": 3
    })

    assert isinstance(results, list)
    assert len(results) > 0
    assert len(results) <= 3

    paper = results[0]
    for key in ("title", "authors", "published", "summary", "url", "pdf_url"):
        assert key in paper


def test_search_arxiv_papers_caps_max_results_at_10():
    results = search_arxiv_papers.invoke({
        "query": "transformers",
        "max_results": 50
    })
    assert len(results) <= 10


def test_fetch_paper_details_known_paper():
    # The LoRA paper — stable, well-known ArXiv ID
    details = fetch_paper_details.invoke({"arxiv_id": "2106.09685"})

    assert "error" not in details
    assert "lora" in details["title"].lower()
    assert isinstance(details["authors"], list)
    assert len(details["authors"]) > 0


def test_fetch_paper_details_accepts_full_url():
    details = fetch_paper_details.invoke({
        "arxiv_id": "http://arxiv.org/abs/2106.09685v1"
    })
    assert "error" not in details
    assert "lora" in details["title"].lower()


def test_fetch_paper_details_unknown_id_returns_error():
    details = fetch_paper_details.invoke({"arxiv_id": "0000.00000"})
    assert "error" in details
