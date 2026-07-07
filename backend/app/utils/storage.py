"""Local storage utilities for reports and podcast outputs."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import settings


def _timestamp() -> str:
    """Return a timestamp string for filenames."""
    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


def save_report(markdown: str, prefix: str = "report") -> Path:
    """
    Save a markdown report to OUTPUT_DIR.

    Returns the path to the saved file.
    """
    name = f"{prefix}_{_timestamp()}.md"
    path = settings.OUTPUT_DIR / name
    path.write_text(markdown, encoding="utf-8")
    return path


def save_podcast_script(script: str, prefix: str = "podcast") -> Path:
    """Save a podcast script to OUTPUT_DIR."""
    name = f"{prefix}_{_timestamp()}.txt"
    path = settings.OUTPUT_DIR / name
    path.write_text(script, encoding="utf-8")
    return path


def save_workflow_result(data: dict[str, Any], prefix: str = "workflow") -> Path:
    """Save workflow result JSON for persistence."""
    name = f"{prefix}_{_timestamp()}.json"
    path = settings.OUTPUT_DIR / name
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    return path
