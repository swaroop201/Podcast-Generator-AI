"""Podcast script and audio generation service."""

from __future__ import annotations

from pathlib import Path

from app.config import settings
from app.services.llm_groq import groq_client
from app.services.tts_service import TTSService
from app.utils.storage import save_podcast_script


class PodcastService:
    """Converts reports to podcast scripts and optionally generates audio."""

    def __init__(self) -> None:
        self._tts = TTSService()

    def generate_script(self, report_markdown: str) -> str:
        """Generate podcast-style script from report."""
        return groq_client.generate_podcast_script(report_markdown)

    def generate_audio(
        self, script: str, prefix: str = "podcast"
    ) -> str | None:
        """
        Generate audio from script using configured TTS engine.

        Returns path to audio file, or None if TTS unavailable.
        """
        if self._tts.engine == "none":
            return None
        from datetime import datetime

        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        path = settings.OUTPUT_DIR / f"{prefix}_{ts}.mp3"
        result = self._tts.synthesize(script[:15000], path)
        return result

    def generate_full(
        self,
        report_markdown: str,
        save_script: bool = True,
        filename_prefix: str = "podcast",
    ) -> tuple[str, str | None, str | None]:
        """
        Generate script and optional audio.

        Returns (script, audio_path_or_none, script_path_or_none).
        """
        script = self.generate_script(report_markdown)
        script_path = None
        if save_script:
            script_path = str(save_podcast_script(script, prefix=filename_prefix))
        audio_path = self.generate_audio(script, prefix=filename_prefix)
        return script, audio_path, script_path
