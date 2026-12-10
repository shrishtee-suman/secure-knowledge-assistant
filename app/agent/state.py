
from typing import TypedDict


class AgentState(TypedDict):
    question: str
    allowed_teams: list[str]
    retrieved_sections: list[dict]
    answer: str
    retry_count: int
    sufficient_context: bool
    search_query: str
