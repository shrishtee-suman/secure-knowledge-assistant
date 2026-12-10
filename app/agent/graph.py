
from langgraph.graph import StateGraph, START, END
from app.agent.state import AgentState
from app.agent.nodes import (
    retrieve_node,
    rewrite_query_node,
    generate_answer_node,
    unknown_answer_node,
)


def route_after_retrieval(state: AgentState) -> str:
    if state["sufficient_context"]:
        return "generate_answer"

    if state.get("retry_count", 0) < 1:
        return "rewrite_query"

    return "unknown_answer"


workflow = StateGraph(AgentState)

workflow.add_node("retrieve", retrieve_node)
workflow.add_node("rewrite_query", rewrite_query_node)
workflow.add_node("generate_answer", generate_answer_node)
workflow.add_node("unknown_answer", unknown_answer_node)

workflow.add_edge(START, "retrieve")

workflow.add_conditional_edges(
    "retrieve",
    route_after_retrieval,
    {
        "generate_answer": "generate_answer",
        "rewrite_query": "rewrite_query",
        "unknown_answer": "unknown_answer",
    }
)

workflow.add_edge("rewrite_query", "retrieve")
workflow.add_edge("generate_answer", END)
workflow.add_edge("unknown_answer", END)

agent = workflow.compile()


def run_agent(question: str, allowed_teams: list[str]) -> dict:
    initial_state = {
        "question": question,
        "allowed_teams": allowed_teams,
        "retrieved_sections": [],
        "answer": "",
        "retry_count": 0,
        "sufficient_context": False,
        "search_query": question,
    }

    return agent.invoke(initial_state)
