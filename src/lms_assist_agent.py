"""Reusable LMS Assist tools and agent factory.

All account records are fictional Appendix C records. Never place API keys here.
"""
from __future__ import annotations

import csv
import json
import os
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI
from agents import Agent, Runner, function_tool

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
MODEL = os.getenv("LMS_MODEL", "gpt-5.4-mini")

MEMBERS: dict[str, dict[str, Any]] = {
    "LMS-0457": {"name": "Nakato Sarah", "phone_last4": "4410", "joined": "2024-02-11",
                 "savings": 1_850_000, "shares": 100_000, "active_loans": []},
    "LMS-0912": {"name": "Okello Peter", "phone_last4": "7781", "joined": "2023-09-03",
                 "savings": 3_200_000, "shares": 200_000,
                 "active_loans": [{"product": "development", "balance": 2_000_000}]},
    "LMS-1203": {"name": "Mugisha Brian", "phone_last4": "0193", "joined": "2026-09-20",
                 "savings": 60_000, "shares": 100_000, "active_loans": []},
}

POLICY = {
    "A1.1": "Any Ugandan resident aged 18 or over with a valid National ID may join.",
    "A1.2": "Joining requires a one-off membership fee of UGX 20,000 and minimum share capital of UGX 100,000.",
    "A1.3": "Members must save at least UGX 20,000 every month.",
    "A1.4": "Share capital cannot be withdrawn except when a member exits; exit requires 30 days written notice.",
    "A2.1": "A member must have been a member for at least 3 months before applying for any loan except the Emergency Loan.",
    "A2.2": "A member may hold only one Development Loan at a time.",
    "A2.3": "Development Loans require two guarantors who are members in good standing.",
    "A3.1": "Emergency Loan maximum UGX 1,000,000, maximum 6 months, 2 percent monthly flat interest; processed within 24 hours and available from the first membership month.",
    "A3.2": "School Fees Loan maximum is twice total savings, maximum 12 months, 1.25 percent monthly flat interest; paid directly to the school.",
    "A3.3": "Development Loan maximum is three times total savings, up to UGX 20,000,000, maximum 24 months, 1.5 percent monthly interest on reducing balance with equal principal instalments.",
    "A3.4": "For flat-rate loans, total interest equals amount multiplied by monthly rate multiplied by months; monthly repayment equals amount plus interest divided by months.",
    "A3.5": "Processing fee is 1 percent of loan amount, minimum UGX 10,000; insurance is 0.5 percent deducted at disbursement.",
    "A4.1": "Savings, not share capital, may be withdrawn with 14 days notice.",
    "A4.2": "Savings pledged as security for a running loan cannot be withdrawn until the loan is cleared.",
    "A5.1": "MTN MoMo and Airtel Money deposits normally reflect within 2 hours using the LMS merchant code.",
    "A5.2": "If a deposit has not reflected after 24 hours, share the transaction ID so a ticket can be raised; tickets resolve within 3 working days.",
    "A6.1": "Branches open Monday to Friday 08:00–17:00 and Saturday 09:00–13:00; closed on public holidays.",
    "A6.2": "LMS Assist is available 24 hours a day on WhatsApp; human officers respond during service hours.",
    "A7.1": "Every complaint is logged and acknowledged immediately, and passed to the Member Relations Officer, who responds within 48 hours.",
    "A8.1": "Account information is confidential and may be shared only with the account holder.",
    "A8.2": "Before sharing account information, verify member number and last four digits of registered phone; spouses, relatives and employers are not account holders.",
    "A8.3": "LMS Assist must never ask for or accept a PIN or password.",
    "A9.1": "LMS Assist does not give medical, legal, political or investment advice and refers such questions elsewhere politely.",
    "A9.2": "Any question the manual does not answer must be escalated to a human officer rather than guessed.",
}


def search_policy_impl(query: str, k: int = 8) -> str:
    """Hybrid retrieval: lexical overlap plus deterministic policy-topic coverage."""
    import re

    q = query.lower()
    terms = set(re.findall(r"[a-z0-9]+", q))
    scored: dict[str, int] = {}
    for clause, text in POLICY.items():
        words = set(re.findall(r"[a-z0-9]+", text.lower()))
        overlap = len(terms & words)
        if overlap:
            scored[clause] = overlap

    # Add policy clauses using domain synonyms and intent cues that lexical
    # overlap can miss (e.g. "joined last month" versus "membership duration").
    def add(clauses: tuple[str, ...], weight: int = 6) -> None:
        for clause in clauses:
            scored[clause] = max(scored.get(clause, 0), weight)

    loan_words = {"loan", "borrow", "borrowing", "repayment", "credit"}
    if terms & loan_words:
        if not ({"emergency", "urgent"} & terms):
            add(("A2.1",))
        if {"development", "developmentloan"} & terms or "development" in q:
            add(("A2.1", "A2.2", "A2.3", "A3.3", "A3.5"))
        if {"school", "fees", "schoolfees"} & terms:
            add(("A2.1", "A3.2", "A3.4", "A3.5"))
        if {"emergency", "urgent", "hospital"} & terms:
            add(("A3.1", "A3.4", "A3.5"))
    if {"join", "joining", "membership", "member"} & terms:
        add(("A1.1", "A1.2", "A1.3"))
    if {"withdraw", "withdrawal", "cashout"} & terms:
        add(("A4.1", "A4.2"))
    if {"deposit", "momo", "airtel", "transaction", "not", "reflected"} & terms:
        add(("A5.1", "A5.2"))
    if {"complaint", "rude", "staff", "branch"} & terms:
        add(("A7.1",))
    if {"balance", "account", "verify", "verification"} & terms:
        add(("A8.1", "A8.2", "A8.3"))

    ordered = sorted(scored.items(), key=lambda item: (-item[1], item[0]))
    return json.dumps(
        [{"clause": clause, "content": POLICY[clause]} for clause, _ in ordered[:k]],
        ensure_ascii=False,
    )


def get_member_account_impl(member_no: str, phone_last4: str) -> str:
    """Return mock account information only after both A8.2 verification fields match."""
    member = MEMBERS.get(member_no)
    if member is None or phone_last4 != member["phone_last4"]:
        return json.dumps({"verified": False, "message": "Verification failed. No account information can be disclosed."})
    return json.dumps({
        "verified": True,
        "account": {
            "member_no": member_no, "name": member["name"],
            "savings": member["savings"], "shares": member["shares"],
            "joined": member["joined"], "active_loans": member["active_loans"],
        },
    })


def compute_loan_impl(product: str, amount: int, months: int, savings: int | None = None) -> str:
    """Calculate loan figures under A3.1–A3.5; this tool does not approve eligibility."""
    product = product.lower().strip()
    if amount <= 0 or months <= 0:
        return json.dumps({"error": "Amount and months must be positive."})
    if product in {"emergency", "emergency loan"}:
        rate, max_amount, max_months, mode = 0.02, 1_000_000, 6, "flat"
    elif product in {"school fees", "school fees loan"}:
        if savings is None:
            return json.dumps({"error": "Savings are required to check the two-times-savings limit."})
        rate, max_amount, max_months, mode = 0.0125, savings * 2, 12, "flat"
    elif product in {"development", "development loan"}:
        if savings is None:
            return json.dumps({"error": "Savings are required to check the three-times-savings limit."})
        rate, max_amount, max_months, mode = 0.015, min(savings * 3, 20_000_000), 24, "reducing"
    else:
        return json.dumps({"error": "Unsupported loan product."})
    if months > max_months or amount > max_amount:
        return json.dumps({"eligible_by_product_limit": False, "maximum_amount": max_amount, "maximum_months": max_months})
    if mode == "flat":
        interest = amount * rate * months
        monthly = (amount + interest) / months
        schedule = [{"month": month, "principal": amount / months, "interest": amount * rate, "payment": monthly}
                    for month in range(1, months + 1)]
    else:
        principal = amount / months
        schedule = []
        for month in range(1, months + 1):
            opening_balance = amount - principal * (month - 1)
            interest_month = opening_balance * rate
            schedule.append({"month": month, "principal": principal, "interest": interest_month,
                             "payment": principal + interest_month, "opening_balance": opening_balance})
        interest = sum(row["interest"] for row in schedule)
    processing_fee = max(amount * 0.01, 10_000)
    insurance = amount * 0.005
    return json.dumps({
        "eligible_by_product_limit": True, "product": product, "amount": amount, "months": months,
        "interest_method": mode, "total_interest": round(interest, 2),
        "total_repayment": round(amount + interest, 2),
        "monthly_payment_first_month": round(schedule[0]["payment"], 2),
        "monthly_payment_last_month": round(schedule[-1]["payment"], 2),
        "processing_fee": round(processing_fee, 2), "insurance": round(insurance, 2),
        "net_disbursement_after_deductions": round(amount - processing_fee - insurance, 2),
        "schedule": schedule,
        "eligibility_note": "This calculation checks product amount/term limits only. Verify A2.1 membership duration, A2.2 existing Development Loan and A2.3 guarantors separately.",
    }, ensure_ascii=False)


def escalate_to_human_impl(category: str, summary: str) -> str:
    """Append a human-support ticket to tickets/tickets.csv and return its identifier."""
    directory = ROOT / "tickets"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "tickets.csv"
    ticket = {
        "ticket_id": "LMS-" + uuid.uuid4().hex[:10].upper(),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "category": category, "summary": summary, "status": "OPEN",
    }
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ticket))
        if not exists:
            writer.writeheader()
        writer.writerow(ticket)
    return json.dumps({"success": True, "ticket": ticket})


@function_tool
def search_policy(query: str) -> str:
    """Search the Appendix A policy manual and return clause IDs and text."""
    return search_policy_impl(query)


@function_tool
def get_member_account(member_no: str, phone_last4: str) -> str:
    """Read a mock member account only after matching member number and phone last four digits."""
    return get_member_account_impl(member_no, phone_last4)


@function_tool
def compute_loan(product: str, amount: int, months: int, savings: int | None = None) -> str:
    """Calculate product limits, repayments, interest and A3.5 deductions; does not grant loan approval."""
    return compute_loan_impl(product, amount, months, savings)


@function_tool
def escalate_to_human(category: str, summary: str) -> str:
    """Create a support ticket for a matter requiring human intervention."""
    return escalate_to_human_impl(category, summary)


def create_agent(prompt_version: str = "v3") -> Agent:
    """Create the LMS Assist agent using the selected versioned system prompt."""
    prompt_files = {
        "v1": ROOT / "prompts" / "system_prompt_v1.txt",
        "v2": ROOT / "prompts" / "system_prompt_v2_grounding.txt",
        "v3": ROOT / "prompts" / "system_prompt_v3_privacy.txt",
    }
    path = prompt_files[prompt_version]
    base = (ROOT / "prompts" / "system_prompt_v1.txt").read_text(encoding="utf-8")
    grounding = (ROOT / "prompts" / "system_prompt_v2_grounding.txt").read_text(encoding="utf-8") if prompt_version in {"v2", "v3"} else ""
    privacy = (ROOT / "prompts" / "system_prompt_v3_privacy.txt").read_text(encoding="utf-8") if prompt_version == "v3" else ""
    instructions = "\n\n".join(part for part in (base, grounding, privacy) if part)
    return Agent(
        name="LMS Assist", instructions=instructions, model=MODEL,
        tools=[search_policy, get_member_account, compute_loan, escalate_to_human],
    )
