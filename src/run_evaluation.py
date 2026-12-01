"""Run the 15 Task 6 cases against LMS Assist and save actual responses.

Usage from repository root:
    python -m src.run_evaluation --prompt v1
    python -m src.run_evaluation --prompt v2
    python -m src.run_evaluation --prompt v3

Requires OPENAI_API_KEY in local .env. Do not commit .env.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
from pathlib import Path

from agents import Runner
from src.lms_assist_agent import ROOT, create_agent

CASES = ROOT / "data" / "task6_evaluation_cases.csv"
OUTPUT = ROOT / "results" / "task6_responses.csv"


async def main(prompt_version: str, output_path: Path) -> None:
    with CASES.open(newline="", encoding="utf-8") as handle:
        cases = list(csv.DictReader(handle))
    agent = create_agent(prompt_version)
    results = []
    for case in cases:
        run = await Runner.run(agent, case["member_message"])
        raw_responses = getattr(run, "raw_responses", []) or []
        usage = []
        for response in raw_responses:
            item = getattr(response, "usage", None)
            if item:
                usage.append({
                    "input_tokens": getattr(item, "input_tokens", None),
                    "output_tokens": getattr(item, "output_tokens", None),
                    "total_tokens": getattr(item, "total_tokens", None),
                })
        tool_types = [
            str(getattr(item, "type", ""))
            for item in (getattr(run, "new_items", []) or [])
            if "tool" in str(getattr(item, "type", "")).lower()
        ]
        results.append({
            "case_id": case["case_id"],
            "assistant_response": str(run.final_output),
            "tool_evidence": ";".join(tool_types),
            "prompt_version": prompt_version,
            "usage_json": json.dumps(usage),
        })
        print(f"Completed {case['case_id']}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "case_id", "assistant_response", "tool_evidence", "prompt_version", "usage_json"
        ])
        writer.writeheader()
        writer.writerows(results)
    print(f"Saved {len(results)} actual responses to {output_path.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", choices=["v1", "v2", "v3"], default="v3")
    parser.add_argument("--output", default="results/task6_responses.csv",
                        help="Output CSV path relative to the repository root")
    args = parser.parse_args()
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    asyncio.run(main(args.prompt, output_path))
