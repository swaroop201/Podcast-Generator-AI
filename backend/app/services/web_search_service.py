"""Web search abstraction for research."""

from __future__ import annotations

import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class WebSearchService:
    """
    Simple web search abstraction.

    Uses DuckDuckGo instant answer API (no API key required).
    For richer results, swap in another provider later.
    """

    def search(self, query: str, num_results: int = 5) -> list[dict[str, str]]:
        """
        Run a web search and return results with title and URL.
        """
        try:
            with httpx.Client(follow_redirects=True) as client:
                resp = client.get(
                    "https://api.duckduckgo.com/",
                    params={"q": query, "format": "json"},
                    timeout=10,
                )
                resp.raise_for_status()
                data = resp.json()

            results: list[dict[str, str]] = []
            for r in data.get("RelatedTopics", [])[:num_results]:
                if isinstance(r, dict) and "FirstURL" in r:
                    results.append({
                        "title": r.get("Text", r.get("FirstURL", "")),
                        "url": r["FirstURL"],
                        "type": "web",
                    })
                elif isinstance(r, dict) and "Topics" in r:
                    for t in r["Topics"][:2]:
                        if isinstance(t, dict) and "FirstURL" in t:
                            results.append({
                                "title": t.get("Text", t.get("FirstURL", "")),
                                "url": t["FirstURL"],
                                "type": "web",
                            })

            return results[:num_results]
        except Exception as e:
            logger.warning("Web search failed: %s", e)
            return []
