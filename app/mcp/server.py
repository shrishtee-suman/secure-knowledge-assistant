
import json
import logging

from datetime import datetime, timezone
from mcp.server.fastmcp import FastMCP

from app.retrieval.vector_store import (
    search_documents,
    collection
)
from app.security.auth import authenticate_api_key


mcp = FastMCP("Secure Knowledge Assistant")

audit_logger = logging.getLogger("audit")


def log_mcp_audit(employee_id, allowed_teams, tool_name, query, outcome):
    """Log MCP activity without API keys or document contents."""

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "employee_id": employee_id,
        "teams": allowed_teams,
        "tool": tool_name,
        "query": query,
        "outcome": outcome
    }

    audit_logger.info(json.dumps(record))


def get_authenticated_user(api_key: str):
    return authenticate_api_key(api_key)


@mcp.tool()
def search_knowledge(question: str, api_key: str) -> list:
    """Search documents accessible to the authenticated employee."""

    user = get_authenticated_user(api_key)
    employee_id = user["employee_id"]
    allowed_teams = user["allowed_teams"]

    try:
        results = search_documents(
            query=question,
            allowed_teams=allowed_teams
        )

        log_mcp_audit(
            employee_id, allowed_teams,
            "search_knowledge", question, "success"
        )

        return results

    except Exception:
        log_mcp_audit(
            employee_id, allowed_teams,
            "search_knowledge", question, "failure"
        )
        raise


@mcp.tool()
def get_document_section(
    document_name: str,
    section_title: str,
    api_key: str
) -> dict:
    """Retrieve a document section only if the employee has access."""

    user = get_authenticated_user(api_key)
    employee_id = user["employee_id"]
    allowed_teams = list(set(user["allowed_teams"]) | {"GENERAL"})

    query = f"{document_name} - {section_title}"

    try:
        results = collection.get(
            where={"team": {"$in": allowed_teams}},
            include=["documents", "metadatas"]
        )

        for document, metadata in zip(
            results["documents"],
            results["metadatas"]
        ):
            if (
                metadata["document_name"] == document_name
                and metadata["section_title"] == section_title
            ):
                log_mcp_audit(
                    employee_id, allowed_teams,
                    "get_document_section", query, "success"
                )

                return {
                    "document_name": document_name,
                    "section_title": section_title,
                    "team": metadata["team"],
                    "version": metadata["version"],
                    "content": document
                }

        log_mcp_audit(
            employee_id, allowed_teams,
            "get_document_section", query, "not_found"
        )

        return {
            "message": "Document section not found or access denied."
        }

    except Exception:
        log_mcp_audit(
            employee_id, allowed_teams,
            "get_document_section", query, "failure"
        )
        raise


@mcp.tool()
def list_sources(api_key: str) -> list:
    """List document sources accessible to the authenticated employee."""

    user = get_authenticated_user(api_key)
    employee_id = user["employee_id"]
    allowed_teams = list(set(user["allowed_teams"]) | {"GENERAL"})

    try:
        results = collection.get(
            where={"team": {"$in": allowed_teams}},
            include=["metadatas"]
        )

        sources = []

        for metadata in results["metadatas"]:
            source = {
                "document_name": metadata["document_name"],
                "section_title": metadata["section_title"],
                "team": metadata["team"],
                "version": metadata["version"]
            }

            if source not in sources:
                sources.append(source)

        log_mcp_audit(
            employee_id, allowed_teams,
            "list_sources", "list accessible sources", "success"
        )

        return sources

    except Exception:
        log_mcp_audit(
            employee_id, allowed_teams,
            "list_sources", "list accessible sources", "failure"
        )
        raise


if __name__ == "__main__":
    mcp.run()
