import os

from dotenv import load_dotenv

load_dotenv()

# Evaluation-only API keys (not production secrets).
os.environ.setdefault("EMP001_API_KEY", "evaluation-secret-emp001")
os.environ.setdefault("EMP002_API_KEY", "evaluation-secret-emp002")
os.environ.setdefault("EMP003_API_KEY", "evaluation-secret-emp003")

EVAL_API_KEYS = {
    "EMP001": os.environ["EMP001_API_KEY"],
    "EMP002": os.environ["EMP002_API_KEY"],
    "EMP003": os.environ["EMP003_API_KEY"],
}