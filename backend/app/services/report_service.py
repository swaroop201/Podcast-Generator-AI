"""Report generation service."""

from __future__ import annotations

from app.services.llm_groq import groq_client
from app.utils.storage import save_report


class ReportService:
    """Generates structured markdown reports from research/video notes."""

    def generate(
        self,
        notes: str,
        save_to_disk: bool = True,
        filename_prefix: str = "report",
    ) -> tuple[str, str | None]:
        """
        Generate markdown report and optionally save to OUTPUT_DIR.

        Returns (report_markdown, saved_path_or_none).
        """
        report = groq_client.generate_report(notes)
        path = None
        if save_to_disk:
            path = str(save_report(report, prefix=filename_prefix))
        return report, path
