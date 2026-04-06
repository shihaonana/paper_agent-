from langgraph.graph import END, START, StateGraph

from app.graph.nodes import (
    analyze_node,
    bibtex_node,
    clustering_node,
    export_node,
    fetch_fulltext_node,
    gap_node,
    method_survey_node,
    qa_node,
    route_node,
    search_node,
)
from app.services.routing_service import RoutingService


def _route_after_search(state):
    if state.get("is_terminated"):
        return END

    mode = state.get("mode", "qa")
    if mode == "search":
        return END
    return "fetch_fulltext"


def _route_after_analyze(state):
    if state.get("is_terminated"):
        return END

    mode = state.get("mode", "qa")
    if mode == "analyze":
        return END
    return "clustering"


def _route_after_bibtex(state):
    if state.get("is_terminated"):
        return END

    mode = state.get("mode", "qa")
    if mode != "qa":
        return END

    routing_service = RoutingService()
    task_type = routing_service.detect_task_type(
        state.get("user_goal", ""),
        state.get("question", ""),
    )

    if task_type == "gap_analysis":
        return "gap"

    if task_type == "method_survey":
        return "method_survey"

    if state.get("question"):
        return "qa"

    return END


def build_paper_agent_workflow():
    graph = StateGraph(dict)

    graph.add_node("route", route_node)
    graph.add_node("search", search_node)
    graph.add_node("fetch_fulltext", fetch_fulltext_node)
    graph.add_node("analyze", analyze_node)
    graph.add_node("clustering", clustering_node)
    graph.add_node("export", export_node)
    graph.add_node("bibtex", bibtex_node)
    graph.add_node("gap", gap_node)
    graph.add_node("method_survey", method_survey_node)
    graph.add_node("qa", qa_node)

    graph.add_edge(START, "route")
    graph.add_edge("route", "search")

    graph.add_conditional_edges("search", _route_after_search)
    graph.add_edge("fetch_fulltext", "analyze")
    graph.add_conditional_edges("analyze", _route_after_analyze)
    graph.add_edge("clustering", "export")
    graph.add_edge("export", "bibtex")
    graph.add_conditional_edges("bibtex", _route_after_bibtex)

    graph.add_edge("gap", END)
    graph.add_edge("method_survey", END)
    graph.add_edge("qa", END)

    return graph.compile()
