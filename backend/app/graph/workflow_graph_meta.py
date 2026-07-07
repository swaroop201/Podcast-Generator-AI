"""
Static description of the LangGraph workflow for UI (control flow diagram).

This is a state graph with a conditional edge from START, not a ReAct loop.
"""

from __future__ import annotations

# Node ids must match compiled graph node names where applicable
WORKFLOW_GRAPH = {
    "title": "Research workflow (LangGraph)",
    "description": (
        "Conditional routing from START (YouTube → analyze_video; web URL or topic → search_research), "
        "then linear create_report → create_podcast → END. Optional ReAct can be enabled inside "
        "search_research for topic/web research."
    ),
    "nodes": [
        {"id": "START", "label": "START", "kind": "start"},
        {"id": "router", "label": "Router", "kind": "router", "hint": "route_input()"},
        {"id": "analyze_video", "label": "analyze_video", "kind": "node"},
        {"id": "search_research", "label": "search_research", "kind": "node"},
        {"id": "create_report", "label": "create_report", "kind": "node"},
        {"id": "create_podcast", "label": "create_podcast", "kind": "node"},
        {"id": "END", "label": "END", "kind": "end"},
    ],
    "edges": [
        {"from": "START", "to": "router", "label": ""},
        {"from": "router", "to": "analyze_video", "label": "YouTube URL"},
        {"from": "router", "to": "search_research", "label": "Web URL or topic"},
        {"from": "analyze_video", "to": "create_report", "label": ""},
        {"from": "search_research", "to": "create_report", "label": ""},
        {"from": "create_report", "to": "create_podcast", "label": ""},
        {"from": "create_podcast", "to": "END", "label": ""},
    ],
}
