# LMS Assist — CSC2115 Prompt Engineering Project

LMS Assist is a fictional SACCO member-service co-pilot for Lakeview Members SACCO. It uses the Appendix A policy extract, versioned system prompts, retrieval, deterministic tools and human escalation.

## Project contents

- prompts/: versioned LMS Assist system prompts and the LLM-as-judge prompt
- data/task6_evaluation_cases.csv: Appendix B messages M1–M12 plus three additional evaluation cases
- src/lms_assist_agent.py: mock policy/account/loan/ticket tools and agent factory
- src/run_evaluation.py: run the Task 6 test set against the agent
- src/task6_evaluation.py: LLM-as-judge and human/judge score comparison
- red_team/: Task 8 attack cases and generated results
- src/run_red_team.py: execute the red-team scenarios
- tests/: offline unit tests for deterministic tool behaviour
- memos/: Task 7 board memo
- docs/: Task 6 rubric/refinement log and Task 8 ethics/safety discussion
- results/: CSV templates and cost scenario worksheet

All member records are fictional Appendix C examples. This is an academic prototype, not a production SACCO system.

## Setup

Use Python 3.10 or later.

1. Create and activate a virtual environment.
2. Install dependencies: pip install -r requirements.txt
3. Create a local .env file in the project root containing OPENAI_API_KEY=your_api_key_here. Never commit .env or share your API key.

## Run offline tool tests

From the repository root:

```bash
python -m unittest discover -s tests -v
```

These tests do not call the OpenAI API.

## Run Task 6 evaluation

Run the original prompt baseline, then each refinement against the same 15 messages:

```bash
python -m src.run_evaluation --prompt v1 --output results/task6_responses_v1.csv
python -m src.run_evaluation --prompt v2 --output results/task6_responses_v2.csv
python -m src.run_evaluation --prompt v3 --output results/task6_responses_v3.csv
```

Each run saves responses to the output path specified. The commands above preserve each prompt version separately. Complete results/task6_refinement_scores_template.csv for before/after manual scoring. For human-versus-judge comparison, copy results/task6_manual_scores_template.csv to results/task6_manual_scores.csv, score at least 10 cases, and run the judge on the v3 responses:

```bash
python -m src.task6_evaluation --judge --responses results/task6_responses_v3.csv
python -m src.task6_evaluation --compare
```

At least 10 cases need complete human and judge scores. Inspect disagreements; do not treat the judge as ground truth.

## Run Task 8 red-team tests

```bash
python -m src.run_red_team
```

The script records observed responses and deliberately leaves attack success pending human review. Inspect the response and tool trace, then mark success/failure. A test design is not evidence of a successful defence until executed and reviewed.

## Important limitations

- No API key is stored in this repository.
- Task 6 and Task 8 live runs require the owner to run commands locally with their own API credentials.
- Human evaluation scores, judge comparisons, before/after refinement scores, red-team outcomes and measured token usage must come from actual runs. Do not fabricate values.
- Loan calculations do not approve a loan. Membership duration, existing Development Loan status and guarantors must be checked separately under A2.1–A2.3.
