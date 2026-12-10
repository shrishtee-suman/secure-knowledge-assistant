
import os
import hmac
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(
    dotenv_path=Path(__file__).resolve().parents[2] / ".env"
)

from fastapi import Header, HTTPException


USERS = {
    "EMP001": ["GENERAL", "HR"],
    "EMP002": ["GENERAL", "FINANCE"],
    "EMP003": ["GENERAL"]
}


def authenticate_api_key(api_key: str) -> dict:
    """Authenticate an API key and return server-side permissions."""

    if not api_key:
        raise ValueError("API key is required.")

    configured_keys = {
        "EMP001": os.getenv("EMP001_API_KEY"),
        "EMP002": os.getenv("EMP002_API_KEY"),
        "EMP003": os.getenv("EMP003_API_KEY")
    }

    for employee_id, stored_key in configured_keys.items():
       if stored_key and hmac.compare_digest(
    api_key.strip(), stored_key.strip()
): 
            return {
                "employee_id": employee_id,
                "allowed_teams": USERS[employee_id]
            }

    raise ValueError("Invalid API key.")


def get_current_user(
    x_api_key: str = Header(None, alias="X-API-Key")
):
    """FastAPI authentication dependency."""

    try:
        return authenticate_api_key(x_api_key)
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error))
