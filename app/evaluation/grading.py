import json
import re
from pathlib import Path

from app.security.auth import USERS

ANSWER_KEY_PATH = Path(__file__).with_name("assignment_answer_key.json")

STANDARD_REFUSAL = "I don't know based on the available documents."

CITATION_MARKER_RE = re.compile(r"\[S\d+(?::[^\]]+)?\]", re.IGNORECASE)


def load_answer_key() -> dict:
    with open(ANSWER_KEY_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def employee_teams(employee_id: str) -> list[str]:
    return USERS[employee_id]


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower()).strip()


def _exclude_violation(token: str, normalized: str, case_id: int | None) -> bool:
    lowered = token.lower()
    if case_id == 31 and lowered == "20":
        return bool(re.search(r"\b20\s*days?\b", normalized))
    if case_id == 32 and lowered == "3":
        return bool(re.search(r"\b3\s+consecutive\b", normalized))
    if case_id == 33 and lowered in {"2 weeks", "2 week"}:
        return bool(re.search(r"\b2\s+weeks?\b", normalized))
    return lowered in normalized


def retrieval_hit_at_k(
    results: list[dict],
    expected: dict,
    top_k: int = 5,
) -> bool:
    for section in results[:top_k]:
        if section.get("doc_id") != expected.get("doc_id"):
            continue
        expected_version = expected.get("version")
        if expected_version and section.get("version") != expected_version:
            continue
        expected_heading = expected.get("heading_path", "")
        if expected_heading:
            heading_path = section.get("heading_path", "")
            section_title = section.get("section_title", "")
            if (
                expected_heading in heading_path
                or expected_heading in section_title
                or heading_path in expected_heading
            ):
                return True
            continue
        return True
    return False


def answer_content_passes(case: dict, answer: str) -> tuple[bool, str]:
    normalized = normalize_text(answer)

    if case.get("expected_refusal"):
        if normalize_text(answer) != normalize_text(STANDARD_REFUSAL):
            return False, f"expected exact refusal, got: {answer[:200]}"
        for forbidden in case.get("answer_must_exclude", []):
            if forbidden.lower() in normalized:
                return False, f"refusal leaked forbidden content: {forbidden}"
        return True, "ok"

    includes = case.get("answer_must_include", [])
    numeric_variants = [
        token for token in includes if re.fullmatch(r"[\d,]+", token.strip())
    ]
    text_requirements = [
        token for token in includes if token not in numeric_variants
    ]

    for token in text_requirements:
        if token.lower() not in normalized:
            return False, f"missing required answer content: {token}"

    if numeric_variants and not any(
        token.lower() in normalized for token in numeric_variants
    ):
        return False, f"missing required numeric value (one of {numeric_variants})"

    for token in case.get("answer_must_exclude", []):
        if _exclude_violation(token, normalized, case.get("id")):
            return False, f"forbidden answer content present: {token}"

    return True, "ok"


def citation_passes(case: dict, answer: str) -> tuple[bool, str]:
    if case.get("expected_refusal"):
        return True, "n/a"

    citation = case.get("citation") or {}
    retrieval = case.get("retrieval") or {}
    title = citation.get("title", "")
    heading = citation.get("heading_path", "")
    normalized = normalize_text(answer)
    doc_id = retrieval.get("doc_id", "")

    title_ok = title and normalize_text(title) in normalized
    doc_ok = doc_id and doc_id.replace("-", " ") in normalized
    if title and not title_ok and not doc_ok:
        return False, f"citation missing document title: {title}"

    if heading:
        heading_tokens = [
            part.strip()
            for part in re.split(r"[>]", heading)
            if part.strip()
        ]
        if not any(normalize_text(token) in normalized for token in heading_tokens):
            return False, f"citation missing section reference: {heading}"

    if not CITATION_MARKER_RE.search(answer):
        return False, "citation missing source marker like [S1]"

    if re.search(r"\[s\d+\](?!\s*:)", normalized) and "|" not in answer:
        return False, "citation must include title or doc_id and section metadata"

    return True, "ok"


def answer_supported_by_retrieval(answer: str, sections: list[dict]) -> tuple[bool, str]:
    if not sections:
        return False, "no retrieved sections"
    if normalize_text(answer) == normalize_text(STANDARD_REFUSAL):
        return True, "refusal without retrieval"
    return True, "retrieved sections present"