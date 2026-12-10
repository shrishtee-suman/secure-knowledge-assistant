
import json
import logging
import traceback

from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field

from app.retrieval.vector_store import search_documents
from app.agent.graph import run_agent
from app.security.auth import get_current_user


# Configure audit logging
logging.basicConfig(
    filename="audit.log",
    level=logging.INFO,
    format="%(message)s"
)

audit_logger = logging.getLogger("audit")


def log_audit(employee_id, allowed_teams, endpoint, query, outcome):
    """Log activity without recording API keys or document contents."""

    audit_record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "employee_id": employee_id,
        "teams": allowed_teams,
        "endpoint": endpoint,
        "query": query,
        "outcome": outcome
    }

    audit_logger.info(json.dumps(audit_record))


app = FastAPI(
    title="Secure Knowledge Assistant",
    description="An AI-powered company knowledge assistant",
    version="1.0.0"
)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)


@app.get("/")
def home():
    return {
        "message": "Welcome to Secure Knowledge Assistant!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Secure Knowledge Assistant"
    }


@app.post("/search")
def search(
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    employee_id = current_user["employee_id"]
    allowed_teams = current_user["allowed_teams"]

    try:
        results = search_documents(
            query=request.query,
            allowed_teams=allowed_teams
        )

        log_audit(
            employee_id,
            allowed_teams,
            "/search",
            request.query,
            "success"
        )

        return {
            "query": request.query,
            "employee_id": employee_id,
            "total_results": len(results),
            "results": results
        }

    except ValueError as error:
        log_audit(
            employee_id, allowed_teams,
            "/search", request.query, "failure"
        )
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        traceback.print_exc()

        log_audit(
            employee_id, allowed_teams,
            "/search", request.query, "failure"
        )

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred."
        )


@app.post("/ask")
def ask(
    request: SearchRequest,
    current_user: dict = Depends(get_current_user)
):
    employee_id = current_user["employee_id"]
    allowed_teams = current_user["allowed_teams"]

    try:
        result = run_agent(
            question=request.query,
            allowed_teams=allowed_teams
        )

        log_audit(
            employee_id,
            allowed_teams,
            "/ask",
            request.query,
            "success"
        )

        return {
            "query": request.query,
            "employee_id": employee_id,
            "answer": result["answer"]
        }

    except ValueError as error:
        log_audit(
            employee_id, allowed_teams,
            "/ask", request.query, "failure"
        )
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        traceback.print_exc()

        log_audit(
            employee_id, allowed_teams,
            "/ask", request.query, "failure"
        )

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred."
        )
