from __future__ import annotations

import re
from typing import Optional


YOUTUBE_REGEX = re.compile(
    r"(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)(?P<id>[A-Za-z0-9_\-]{6,})",
    re.IGNORECASE,
)

URL_REGEX = re.compile(
    r"^https?://[^\s/$.?#].[^\s]*$",  # reasonably permissive HTTP/HTTPS URL
    re.IGNORECASE,
)


def is_youtube_url(text: str) -> bool:
    """Return True if the text looks like a YouTube video URL."""

    return bool(YOUTUBE_REGEX.search(text.strip()))


def extract_youtube_id(text: str) -> Optional[str]:
    """Extract the YouTube video ID from a URL-like string, if present."""

    match = YOUTUBE_REGEX.search(text.strip())
    if not match:
        return None
    return match.group("id")


def is_web_url(text: str) -> bool:
    """Return True if the text looks like a generic HTTP/HTTPS URL."""

    return bool(URL_REGEX.match(text.strip()))

