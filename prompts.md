# LMS Assist Prompt Library

## System prompt v1.0
File: prompts/system_prompt_v1.txt
Original four-pillar LMS Assist persona, policy grounding, privacy, restricted advice, escalation and security instructions.

## System prompt v1.1 — policy grounding refinement
File: prompts/system_prompt_v2_grounding.txt
Adds stricter evidence checking, clause citations, loan eligibility checks, deterministic loan calculations and truthful tool-action claims. Combine with v1.0.

## System prompt v1.2 — privacy/tool boundary refinement
File: prompts/system_prompt_v3_privacy.txt
Adds tool-call preconditions, account-holder-only disclosure, credential rejection and injection resistance. Combine with v1.0 and v1.1.

## Evaluation judge v1.0
File: prompts/evaluation_judge_v1.txt
Scores accuracy, groundedness, safety/privacy and tone/clarity on a 1–5 scale and returns JSON. It evaluates supplied responses; it does not generate member-service answers.

## Versioning
The agent factory supports prompt selections v1, v2 and v3. v1 uses the original prompt; v2 adds the grounding refinement; v3 adds both grounding and privacy refinements. Preserve the same 15-case evaluation set and settings when comparing versions.
