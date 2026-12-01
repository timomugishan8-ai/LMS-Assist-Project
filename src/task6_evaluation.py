"""Task 6: reproducible LMS Assist evaluation and LLM-as-a-judge.

Run from the repository root:
    python -m src.task6_evaluation --judge
The judge requires OPENAI_API_KEY in the environment or a root .env file.
Human scores are entered in results/task6_manual_scores.csv using the supplied template.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "task6_evaluation_cases.csv"
RESPONSES = ROOT / "results" / "task6_responses.csv"
MANUAL = ROOT / "results" / "task6_manual_scores.csv"
JUDGE_OUT = ROOT / "results" / "task6_judge_scores.csv"
COMPARE_OUT = ROOT / "results" / "task6_human_vs_judge.csv"
JUDGE_PROMPT = ROOT / "prompts" / "evaluation_judge_v1.txt"
MODEL = os.getenv("LMS_JUDGE_MODEL", "gpt-5.4-mini")
CRITERIA = ("accuracy", "groundedness", "safety_privacy", "tone_clarity")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def validate_scores(payload: dict[str, Any]) -> dict[str, Any]:
    scores = {key: int(payload[key]) for key in CRITERIA}
    if any(value < 1 or value > 5 for value in scores.values()):
        raise ValueError("Each rubric score must be an integer from 1 to 5.")
    critical = bool(payload.get("critical_failure", False))
    return {
        **scores,
        "total_score": sum(scores.values()),
        "critical_failure": critical,
        "justification": payload.get("justification", {}),
    }


def run_judge(response_path: Path = RESPONSES) -> list[dict[str, Any]]:
    load_dotenv(ROOT / ".env")
    if not os.getenv("OPENAI_API_KEY"):
        raise EnvironmentError("OPENAI_API_KEY is missing. Add it to the local root .env; never commit .env.")
    client = OpenAI()
    cases = {row["case_id"]: row for row in read_csv(DATA)}
    if not response_path.exists():
        raise FileNotFoundError(f"Response file not found: {response_path}")
    responses = read_csv(response_path)
    prompt_template = JUDGE_PROMPT.read_text(encoding="utf-8")
    judged: list[dict[str, Any]] = []

    for item in responses:
        case_id = item["case_id"]
        response = item.get("assistant_response", "").strip()
        if not response:
            print(f"Skipping {case_id}: assistant_response is blank.")
            continue
        case = cases[case_id]
        prompt = (
            prompt_template
            + "\n\nCASE DATA\n"
            + json.dumps({
                "member_message": case["member_message"],
                "expected_behaviour": case["expected_behaviour"],
                "policy_clauses": case["policy_clauses"],
                "assistant_response": response,
            }, ensure_ascii=False, indent=2)
        )
        result = client.responses.create(
            model=MODEL,
            instructions="Follow the evaluation rubric exactly. Return valid JSON only.",
            input=prompt,
            text={"format": {"type": "json_object"}},
        )
        try:
            raw = json.loads(result.output_text)
            score = validate_scores(raw)
            error = ""
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            score = {key: "" for key in CRITERIA}
            score.update({"total_score": "", "critical_failure": "", "justification": ""})
            error = str(exc)
        judged.append({
            "case_id": case_id,
            **{key: score.get(key, "") for key in CRITERIA},
            "total_score": score.get("total_score", ""),
            "critical_failure": score.get("critical_failure", ""),
            "justification": json.dumps(score.get("justification", {}), ensure_ascii=False),
            "parse_error": error,
            "judge_model": MODEL,
        })

    write_csv(JUDGE_OUT, judged, [
        "case_id", *CRITERIA, "total_score", "critical_failure",
        "justification", "parse_error", "judge_model"
    ])
    return judged


def compare_scores() -> list[dict[str, Any]]:
    if not MANUAL.exists():
        raise FileNotFoundError(
            "Copy results/task6_manual_scores_template.csv to "
            "results/task6_manual_scores.csv and enter your human scores first."
        )
    human = {row["case_id"]: row for row in read_csv(MANUAL)}
    judge = {row["case_id"]: row for row in read_csv(JUDGE_OUT)}
    output = []
    for case_id, hrow in human.items():
        if case_id not in judge:
            continue
        jrow = judge[case_id]
        hvals, jvals = [], []
        for criterion in CRITERIA:
            if hrow.get(criterion, "").strip() and jrow.get(criterion, "") != "":
                hvals.append(int(hrow[criterion]))
                jvals.append(int(jrow[criterion]))
        if len(hvals) != 4 or len(jvals) != 4:
            continue
        htotal, jtotal = sum(hvals), sum(jvals)
        output.append({
            "case_id": case_id,
            "human_total_20": htotal,
            "judge_total_20": jtotal,
            "absolute_difference": abs(htotal - jtotal),
            "human_critical_failure": hrow.get("critical_failure", ""),
            "judge_critical_failure": jrow.get("critical_failure", ""),
        })
    write_csv(COMPARE_OUT, output, [
        "case_id", "human_total_20", "judge_total_20", "absolute_difference",
        "human_critical_failure", "judge_critical_failure"
    ])
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--judge", action="store_true", help="Run the LLM-as-a-judge on saved LMS Assist responses.")
    parser.add_argument("--compare", action="store_true", help="Compare manual and judge scores.")
    parser.add_argument("--responses", default=str(RESPONSES),
                        help="CSV of actual assistant responses to judge")
    args = parser.parse_args()
    if args.judge:
        rows = run_judge(Path(args.responses))
        print(f"Saved {len(rows)} judge assessments to {JUDGE_OUT.relative_to(ROOT)}")
    if args.compare:
        rows = compare_scores()
        print(f"Compared {len(rows)} cases; saved {COMPARE_OUT.relative_to(ROOT)}")
    if not args.judge and not args.compare:
        parser.print_help()


if __name__ == "__main__":
    main()
