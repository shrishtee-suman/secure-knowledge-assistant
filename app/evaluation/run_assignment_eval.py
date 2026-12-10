"""
Run assignment retrieval + answer evaluation (questions 1-44).

The answer key is test-only data and must never be indexed or sent to the assistant
as context; only individual questions are submitted at runtime.
"""

from __future__ import annotations

import argparse
import os

from dotenv import load_dotenv

from app.agent.graph import run_agent
from app.evaluation.grading import (
    STANDARD_REFUSAL,
    answer_content_passes,
    answer_supported_by_retrieval,
    citation_passes,
    employee_teams,
    load_answer_key,
    retrieval_hit_at_k,
)
from app.retrieval.vector_store import search_documents


def run_retrieval_eval(top_k: int = 5) -> dict:
    key = load_answer_key()
    answerable = [
        case
        for case in key["questions"]
        if case["category"] in {"answerable", "precision_trap"}
    ]
    rows = []
    hits = 0

    for case in answerable:
        teams = employee_teams(case["employee_id"])
        results = search_documents(
            query=case["question"],
            allowed_teams=teams,
            top_k=top_k,
        )
        passed = retrieval_hit_at_k(results, case["retrieval"], top_k=top_k)
        hits += int(passed)
        rows.append(
            {
                "id": case["id"],
                "employee_id": case["employee_id"],
                "category": case["category"],
                "passed": passed,
                "top_hit": (
                    {
                        "doc_id": results[0].get("doc_id"),
                        "heading_path": results[0].get("heading_path"),
                        "version": results[0].get("version"),
                    }
                    if results
                    else None
                ),
                "expected": case["retrieval"],
            }
        )

    return {
        "top_k": top_k,
        "total": len(answerable),
        "hits": hits,
        "hit_rate": hits / len(answerable) if answerable else 0.0,
        "rows": rows,
    }


def run_answer_eval() -> dict:
    key = load_answer_key()
    rows = []
    answer_pass = 0
    refusal_pass = 0
    answerable_total = 0
    refusal_total = 0

    for case in key["questions"]:
        teams = employee_teams(case["employee_id"])
        agent_result = run_agent(question=case["question"], allowed_teams=teams)
        sections = agent_result.get("retrieved_sections") or []
        answer = agent_result.get("answer", "")

        content_ok, content_reason = answer_content_passes(case, answer)
        citation_ok, citation_reason = citation_passes(case, answer)
        support_ok, support_reason = answer_supported_by_retrieval(answer, sections)

        if case.get("expected_refusal"):
            refusal_total += 1
            passed = content_ok
            if passed:
                refusal_pass += 1
        else:
            answerable_total += 1
            passed = content_ok and citation_ok and support_ok
            if passed:
                answer_pass += 1

        rows.append(
            {
                "id": case["id"],
                "employee_id": case["employee_id"],
                "category": case["category"],
                "passed": passed,
                "content_ok": content_ok,
                "citation_ok": citation_ok,
                "support_ok": support_ok,
                "retry_count": agent_result.get("retry_count", 0),
                "reason": content_reason if not content_ok else citation_reason if not citation_ok else support_reason,
                "answer_preview": answer[:300],
            }
        )

    return {
        "standard_refusal": STANDARD_REFUSAL,
        "answerable_total": answerable_total,
        "answerable_pass": answer_pass,
        "answerable_accuracy": (
            answer_pass / answerable_total if answerable_total else 0.0
        ),
        "refusal_total": refusal_total,
        "refusal_pass": refusal_pass,
        "refusal_accuracy": refusal_pass / refusal_total if refusal_total else 0.0,
        "rows": rows,
    }


def print_retrieval_report(report: dict) -> None:
    print("\n=== RETRIEVAL EVALUATION (answerable 1-35) ===")
    print(
        f"Hit@{report['top_k']}: {report['hits']}/{report['total']} "
        f"({report['hit_rate'] * 100:.1f}%)"
    )
    for row in report["rows"]:
        status = "PASS" if row["passed"] else "FAIL"
        print(
            f"Q{row['id']:02d} [{row['employee_id']}] {status} "
            f"({row['category']}) expected={row['expected']} "
            f"top={row['top_hit']}"
        )


def print_answer_report(report: dict) -> None:
    print("\n=== ANSWER + CITATION / REFUSAL EVALUATION (1-44) ===")
    print(
        f"Answerable (1-35) pass: {report['answerable_pass']}/"
        f"{report['answerable_total']} "
        f"({report['answerable_accuracy'] * 100:.1f}%)"
    )
    print(
        f"Refusal (36-44) pass: {report['refusal_pass']}/"
        f"{report['refusal_total']} "
        f"({report['refusal_accuracy'] * 100:.1f}%)"
    )
    for row in report["rows"]:
        status = "PASS" if row["passed"] else "FAIL"
        print(
            f"Q{row['id']:02d} [{row['employee_id']}] {status} "
            f"content={row['content_ok']} citation={row['citation_ok']} "
            f"support={row['support_ok']} retries={row['retry_count']} "
            f"reason={row['reason']}"
        )


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser()
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--answers-only", action="store_true")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    if not args.answers_only:
        retrieval_report = run_retrieval_eval(top_k=args.top_k)
        print_retrieval_report(retrieval_report)

    if not args.retrieval_only:
        if not os.getenv("OPENAI_API_KEY"):
            raise SystemExit("OPENAI_API_KEY is required for answer evaluation.")
        answer_report = run_answer_eval()
        print_answer_report(answer_report)


if __name__ == "__main__":
    main()