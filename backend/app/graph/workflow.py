"""LangGraph workflow definition."""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.graph.state import ResearchState
from app.graph.router import route_input
from app.graph.nodes.search_research import search_research_node
from app.graph.nodes.analyze_video import analyze_video_node
from app.graph.nodes.create_report import create_report_node
from app.graph.nodes.create_podcast import create_podcast_node


def build_workflow() -> StateGraph:
    """
    Build the research assistant LangGraph workflow.

    Flow:
    - START -> router -> analyze_video | search_research
    - analyze_video -> create_report
    - search_research -> create_report
    - create_report -> create_podcast
    - create_podcast -> END
    """
    graph = StateGraph(ResearchState)

    graph.add_node("search_research", search_research_node)
    graph.add_node("analyze_video", analyze_video_node)
    graph.add_node("create_report", create_report_node)
    graph.add_node("create_podcast", create_podcast_node)

    graph.add_conditional_edges("__start__", route_input)
    graph.add_edge("search_research", "create_report")
    graph.add_edge("analyze_video", "create_report")
    graph.add_edge("create_report", "create_podcast")
    graph.add_edge("create_podcast", END)

    return graph


# Compiled workflow for reuse
workflow = build_workflow().compile()
