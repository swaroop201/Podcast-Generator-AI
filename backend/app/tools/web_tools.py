"""Web scraping and search tools."""

from __future__ import annotations

import re
from typing import Any

import httpx
from bs4 import BeautifulSoup


def fetch_page_text(url: str, max_chars: int = 50000) -> tuple[str, str]:
    """
    Fetch a web page and extract main text content.

    Returns (cleaned_text, page_title).
    """
    try:
        with httpx.Client(follow_redirects=True) as client:
            resp = client.get(url, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            for tag in soup(["script", "style", "nav", "footer", "aside"]):
                tag.decompose()

            title = ""
            if soup.title:
                title = soup.title.get_text(strip=True) or url

            text_parts: list[str] = []
            for elem in soup.find_all(["p", "h1", "h2", "h3", "li"]):
                t = elem.get_text(strip=True)
                if t:
                    text_parts.append(t)

            combined = "\n\n".join(text_parts)
            combined = re.sub(r"\s+", " ", combined)
            combined = combined.strip()[:max_chars]
            return combined, title
    except Exception as e:
        return f"[Error fetching page: {e}]", url
