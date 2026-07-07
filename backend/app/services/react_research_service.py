"""ReAct-style research service for topic/web inputs."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent

from app.services.llm_groq import groq_client
from app.services.web_search_service import WebSearchService
from app.tools.web_tools import fetch_page_text


@tool
def web_search_tool(query: str) -> str:
    """Search the web and return top results with titles and URLs."""
    results = WebSearchService().search(query, num_results=5)
    if not results:
        return "No web search results found."
    lines = []
    for i, r in enumerate(results, start=1):
        lines.append(f"{i}. {r.get('title', 'Untitled')} - {r.get('url', '')}")
    return "\n".join(lines)


@tool
def fetch_url_tool(url: str) -> str:
    """Fetch page content from a URL and return condensed text."""
    text, title = fetch_page_text(url, max_chars=12000)
    if not text or text.startswith("[Error"):
        return f"Failed to fetch {url}: {text}"
    return f"Title: {title or url}\n\n{text[:9000]}"


class ReactResearchService:
    """Runs a constrained ReAct agent using web search and URL fetch tools."""

    def __init__(self) -> None:
        self._agent = create_react_agent(groq_client.llm, [web_search_tool, fetch_url_tool])

    def research_topic(self, query: str) -> str:
        prompt = (
            "You are doing web research with tools.\n"
            "Use web_search_tool to find sources, then fetch_url_tool for the most relevant pages.\n"
            "Return concise research notes with:\n"
            "1) key findings,\n2) evidence highlights,\n3) open questions.\n"
            "Cite URLs inline where possible.\n\n"
            f"Topic: {query}"
        )
        result: dict[str, Any] = self._agent.invoke({"messages": [("user", prompt)]})
        messages = result.get("messages", [])
        if not messages:
            return f"No ReAct output generated for topic: {query}"
        return str(messages[-1].content)

    def research_web_url(self, url: str) -> str:
        prompt = (
            "You are analyzing one web page.\n"
            "Use fetch_url_tool on the provided URL and produce structured notes with:\n"
            "summary, major claims, risks/limitations, and 3 follow-up questions.\n\n"
            f"URL: {url}"
        )
        result: dict[str, Any] = self._agent.invoke({"messages": [("user", prompt)]})
        messages = result.get("messages", [])
        if not messages:
            return f"No ReAct output generated for URL: {url}"
        return str(messages[-1].content)
