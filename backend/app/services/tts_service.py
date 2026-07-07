"""TTS service using gTTS (Google Text-to-Speech). Free, no API key."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class TTSService:
    """
    Text-to-speech using gTTS.

    Free, no API key, works everywhere. Requires internet.
    """

    def __init__(self) -> None:
        self._engine = "gtts" if settings.TTS_ENABLED else "none"
        if self._engine == "gtts":
            try:
                import gtts  # noqa: F401
            except ImportError:
                logger.warning("gTTS not installed. Run: pip install gtts")
                self._engine = "none"

    def synthesize(self, text: str, output_path: Path | str) -> Optional[str]:
        """
        Generate audio from text and save as MP3.

        Returns the path as a string if successful, None otherwise.
        """
        if self._engine != "gtts":
            return None
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix.lower() != ".mp3":
            path = path.with_suffix(".mp3")
        try:
            from gtts import gTTS

            # gTTS has a ~5000 char limit per request; use first chunk for simplicity
            text_trimmed = text[:4500].strip() or "No content."
            tts = gTTS(text=text_trimmed, lang=settings.TTS_LANG, slow=False)
            tts.save(str(path))
            return str(path)
        except Exception as e:
            logger.warning("gTTS error: %s", e)
            return None

    @property
    def engine(self) -> str:
        return self._engine
