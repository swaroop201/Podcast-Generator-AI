"""YouTube transcript fetching and cleanup."""

from __future__ import annotations

import logging
import re
from typing import List

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

logger = logging.getLogger(__name__)

# Max chars per chunk for summarization (to avoid token limits)
CHUNK_SIZE = 12000


class TranscriptService:
    """Service for fetching and processing YouTube transcripts."""

    def fetch_youtube_transcript(self, video_id: str) -> str:
        """
        Fetch transcript for a YouTube video.

        Returns cleaned transcript text, or empty string on failure.
        Uses youtube-transcript-api v1.x: YouTubeTranscriptApi().fetch(video_id).
        """
        try:
            api = YouTubeTranscriptApi()
            result = api.fetch(video_id)
        except (NoTranscriptFound, TranscriptsDisabled, VideoUnavailable) as e:
            logger.warning("Transcript unavailable for %s: %s", video_id, e)
            return ""
        except Exception as e:
            logger.exception("Error fetching transcript for %s: %s", video_id, e)
            return ""

        # FetchedTranscript has .snippets (list of FetchedTranscriptSnippet with .text)
        if not result or not getattr(result, "snippets", None):
            return ""
        segments: List[str] = [s.text for s in result.snippets]
        full_text = " ".join(segments)
        return self._clean_transcript(full_text)

    def _clean_transcript(self, text: str) -> str:
        """Clean and normalize transcript text."""
        text = re.sub(r"\s+", " ", text)
        text = text.strip()
        return text

    def chunk_for_summarization(self, text: str, max_chars: int = CHUNK_SIZE) -> list[str]:
        """
        Split long transcript into chunks suitable for LLM summarization.
        Tries to split at sentence boundaries.
        """
        if len(text) <= max_chars:
            return [text]

        chunks: list[str] = []
        current = ""
        for part in text.split(". "):
            if len(current) + len(part) + 2 > max_chars and current:
                chunks.append(current.strip())
                current = part
            else:
                current = current + (". " if current else "") + part
        if current:
            chunks.append(current.strip())
        return chunks
