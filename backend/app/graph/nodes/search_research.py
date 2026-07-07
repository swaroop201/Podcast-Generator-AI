"""Search and research node for web URLs and topic queries."""

from __future__ import annotations

from typing import Any

from app.graph.state import ResearchState
from app.services.llm_groq import groq_client
from app.services.react_research_service import ReactResearchService
from app.services.web_search_service import WebSearchService
from app.tools.web_tools import fetch_page_text


def search_research_node(state: ResearchState) -> dict[str, Any]:
    """
    For web URL: fetch page text. For topic: use web search + LLM to synthesize.

    Returns updates for research_notes and sources.
    """
    input_type = state.get("input_type", "topic")
    user_input = state.get("user_input", "").strip()
    web_url = state.get("web_url")
    use_react = bool(state.get("use_react", False))

    sources: list[dict[str, str]] = []
    research_notes = ""
    workflow_mode = "react" if use_react else "standard"

    if input_type == "web" and web_url:
        text, title = fetch_page_text(web_url)
        sources.append({"title": title or web_url, "url": web_url, "type": "web"})
        if use_react:
            try:
                research_notes = ReactResearchService().research_web_url(web_url)
            except Exception:
                research_notes = text
        else:
            research_notes = text
        if not research_notes or str(research_notes).startswith("[Error"):
            research_notes = f"Could not extract content from {web_url}. Title: {title}"
    else:
        # Topic query: search and synthesize
        search_svc = WebSearchService()
        results = search_svc.search(user_input, num_results=5)
        for r in results:
            sources.append(r)
        if use_react:
            try:
                research_notes = ReactResearchService().research_topic(user_input)
            except Exception:
                research_notes = ""
        if not research_notes:
            for r in results:
                try:
                    text, _ = fetch_page_text(r["url"], max_chars=8000)
                    if text and not text.startswith("[Error"):
                        research_notes += f"\n\n--- Source: {r.get('title', r['url'])} ---\n{text[:8000]}"
                except Exception:
                    pass

        if not research_notes:
            research_notes = f"No substantial content found for topic: {user_input}"
        elif not use_react:
            research_notes = groq_client.summarize(research_notes, max_words=500)

    return {
        "research_notes": research_notes,
        "sources": sources,
        "workflow_mode": workflow_mode,
    }
