"""Report creation node."""

from __future__ import annotations

from typing import Any

from app.graph.state import ResearchState
from app.services.report_service import ReportService


def create_report_node(state: ResearchState) -> dict[str, Any]:
    """
    Combine research_notes and video_notes, generate markdown report, save to disk.
    """
    research = state.get("research_notes", "")
    video = state.get("video_notes", "")
    sources = state.get("sources", [])

    combined = ""
    if research:
        combined += f"# Research Notes\n{research}\n\n"
    if video:
        combined += f"# Video Analysis\n{video}\n\n"
    if sources:
        refs = "\n".join(f"- {s.get('title', '')} ({s.get('url', '')})" for s in sources)
        combined += f"# Sources\n{refs}"

    if not combined.strip():
        return {"report_markdown": "# No Content\nNo research or video data to report."}

    svc = ReportService()
    run_id = state.get("workflow_run_id", "").strip()
    prefix = f"report_{run_id}" if run_id else "report"
    report, report_path = svc.generate(
        combined,
        save_to_disk=True,
        filename_prefix=prefix,
    )

    return {"report_markdown": report, "report_path": report_path}
