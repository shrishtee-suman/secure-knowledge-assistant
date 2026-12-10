
import json
import logging

from datetime import datetime, timezone
from mcp.server.fastmcp import FastMCP

from app.retrieval import vector_store
from app.retrieval.vector_store import find_document_section, search_documents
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
    api_key: str,
    heading_path: str = "",
    subsection_title: str = "",
) -> dict:
    """Retrieve a document section only if the employee has access."""

    user = get_authenticated_user(api_key)
    employee_id = user["employee_id"]
    allowed_teams = list(set(user["allowed_teams"]) | {"GENERAL"})

    query = heading_path or subsection_title or f"{document_name} - {section_title}"

    try:
        section = find_document_section(
            document_name=document_name,
            section_title=section_title,
            allowed_teams=allowed_teams,
            heading_path=heading_path,
            subsection_title=subsection_title,
        )

        if section:
            log_mcp_audit(
                employee_id, allowed_teams,
                "get_document_section", query, "success"
            )
            return section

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
        results = vector_store.collection.get(
            where={"team": {"$in": allowed_teams}},
            include=["metadatas"]
        )

        sources = []

        for metadata in results["metadatas"]:
            source = {
                "document_name": metadata["document_name"],
                "title": metadata.get("title", metadata["document_name"]),
                "doc_id": metadata.get("doc_id", ""),
                "section_title": metadata["section_title"],
                "subsection_title": metadata.get("subsection_title", ""),
                "heading_path": metadata.get(
                    "heading_path",
                    metadata["section_title"],
                ),
                "team": metadata["team"],
                "version": metadata["version"],
                "date": metadata.get("date", ""),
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
