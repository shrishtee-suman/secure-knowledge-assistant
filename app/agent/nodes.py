
from app.retrieval.vector_store import search_documents
from app.agent.answer_generator import generate_answer
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

load_dotenv()

llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
    temperature=0
)


def retrieve_node(state: dict) -> dict:
    """Retrieve documents accessible to the authenticated employee."""

    query = state.get("search_query") or state["question"]

    sections = search_documents(
        query=query,
        allowed_teams=state["allowed_teams"],
        top_k=5,
    )

    return {
        "retrieved_sections": sections,
        "sufficient_context": bool(sections)
    }


def rewrite_query_node(state: dict) -> dict:
    """Rewrite the question once if initial retrieval finds nothing."""

    prompt = f"""
    Rewrite this employee question as a clearer search query.
    Preserve its original meaning. Do not answer it.

    Question: {state['question']}
    """

    response = llm.invoke(prompt)

    return {
        "search_query": response.content.strip(),
        "retry_count": state.get("retry_count", 0) + 1
    }


def generate_answer_node(state: dict) -> dict:
    """Generate an answer using only retrieved document sections."""

    answer = generate_answer(
        question=state["question"],
        retrieved_sections=state["retrieved_sections"],
        allowed_teams=state["allowed_teams"],
    )

    return {"answer": answer}


def unknown_answer_node(state: dict) -> dict:
    """Return a safe response when retrieval finds no relevant content."""

    return {
        "answer": "I don't know based on the available documents."
    }
