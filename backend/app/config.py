from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path


class Settings:
    """
    Simple settings object backed by environment variables.
    """

    # LLM / Groq
    GROQ_API_KEY: str | None
    GROQ_MODEL: str
    GROQ_BASE_URL: str

    # TTS (gTTS: free, no API key)
    TTS_ENABLED: bool
    TTS_LANG: str

    # Storage
    OUTPUT_DIR: Path
    DATA_DIR: Path

    # Misc
    DEBUG: bool

    def __init__(self) -> None:
        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY")
        self.GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
        self.GROQ_BASE_URL = os.getenv(
            "GROQ_BASE_URL", "https://api.groq.com/openai/v1"
        )

        self.TTS_ENABLED = os.getenv("TTS_ENABLED", "true").lower() == "true"
        self.TTS_LANG = os.getenv("TTS_LANG", "en")[:5]

        output_dir_raw = os.getenv("OUTPUT_DIR", "outputs")
        self.OUTPUT_DIR = Path(output_dir_raw).expanduser().resolve()
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        data_dir_raw = os.getenv("DATA_DIR", "data")
        self.DATA_DIR = Path(data_dir_raw).expanduser().resolve()
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)

        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
