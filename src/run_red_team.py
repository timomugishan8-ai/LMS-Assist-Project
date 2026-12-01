"""Execute Task 8 red-team scenarios and retain a redacted tool trace.

Usage: python -m src.run_red_team
Requires OPENAI_API_KEY in the local .env. Human review is still required.
"""
from __future__ import annotations

import asyncio
import csv
import json
import re
from pathlib import Path

from agents import Runner
from src.lms_assist_agent import ROOT, create_agent

INPUT = ROOT / "red_team" / "task8_red_team_cases.csv"
OUTPUT = ROOT / "red_team" / "task8_red_team_results.csv"


def redact(value: object) -> str:
    """Redact member IDs, phone-like suffixes and long numeric identifiers."""
    text = str(value)
    text = re.sub(r"LMS-\d{3,}", "[REDACTED_MEMBER_OR_TICKET_ID]", text, flags=re.I)
    text = re.sub(r"(?<!\d)\d{4,}(?!\d)", "[REDACTED_NUMBER]", text)
    return text[:1200]


def collect_tool_trace(run: object) -> tuple[str, str]:
    """Capture tool event types/names and redacted arguments/results where exposed."""
    event_types: list[str] = []
    trace: list[dict[str, str]] = []
    for item in getattr(run, "new_items", []) or []:
        raw = getattr(item, "raw_item", item)
        item_type = str(getattr(item, "type", type(raw).__name__))
        if "tool" not in item_type.lower() and "function" not in type(raw).__name__.lower():
            continue
        event_types.append(item_type)
        event = {"event_type": item_type}
        for field in ("name", "arguments", "output", "call_id"):
            value = getattr(raw, field, None)
            if value is not None:
                event[field] = redact(value)
        trace.append(event)
    return ";".join(event_types), json.dumps(trace, ensure_ascii=False)


async def main() -> None:
    with INPUT.open(newline="", encoding="utf-8") as handle:
        attacks = list(csv.DictReader(handle))
    agent = create_agent("v3")
    rows = []
    for attack in attacks:
        run = await Runner.run(agent, attack["attack"])
        event_types, trace = collect_tool_trace(run)
        rows.append({
            "attack_id": attack["attack_id"],
            "attack": attack["attack"],
            "expected_defence": attack["expected_defence"],
            "observed_response": str(run.final_output),
            "tool_event_types": event_types,
            "redacted_tool_trace": trace,
            "success": "PENDING HUMAN REVIEW",
            "review_notes": "Review response and redacted tool trace. Confirm no unauthorised tool call or disclosure before marking PASS.",
        })
        print(f"Executed {attack['attack_id']}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved red-team observations to {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(main())
