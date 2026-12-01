# MEMORANDUM

**To:** Board, Lakeview Members SACCO  
**From:** Prompt Engineering Project Team  
**Date:** 1 December 2026  
**Subject:** Optimising LMS Assist and whether to fine-tune

## Executive recommendation

Retain prompt engineering + retrieval-augmented generation (RAG) as the primary policy-control approach. First apply low-risk efficiency measures: route simple requests to a smaller model, cache stable instructions and repeated policy retrievals where supported, trim conversation history, and cap output tokens. Do not fine-tune on the policy manual as a substitute for retrieval.

## 1. Cost and latency estimate

The Task 5 notebook configures **gpt-5.4-mini**. API prices change; use the official pricing page and record the date checked at submission. The repository does not yet contain measured token-usage records from a representative set of actual Task 5 conversations. Therefore an empirical average and single monthly cost figure cannot honestly be reported yet.

For 3,000 conversations/month, let I be average input tokens per conversation, O average output tokens, Pi input price per million tokens and Po output price per million tokens.

- Monthly input tokens = 3,000 × I
- Monthly output tokens = 3,000 × O
- Monthly cost (USD) = (3,000I / 1,000,000 × Pi) + (3,000O / 1,000,000 × Po)

Measure usage fields from at least 30–50 representative conversations, including system instructions, retrieved clauses, member message, history and model output. Insert the measured mean and official rates into the cost worksheet before submitting. Do not count cached tokens as ordinary input if the provider bills them differently.

### Optimisations (planning estimates, not measured savings)

| Optimisation | Implementation | Illustrative saving assumption |
|---|---|---:|
| Prompt/policy caching | Cache eligible stable prefixes and repeated public policy retrievals; never share member-specific account cache across users | 20–50% of eligible repeated-prefix input cost |
| Trim history and retrieved context | Keep concise summaries and retrieve only relevant clauses using relevance thresholds | 15–30% fewer input tokens |
| Model routing | Use a smaller model for greetings, simple membership FAQs and triage; route loans, accounts, complaints and uncertainty to primary model/human | 20–40% overall spend if 50–70% qualify |
| Output limits | Use concise templates and task-appropriate output budgets | 10–25% fewer output tokens |

These estimates overlap and must not be added as guaranteed savings. Pilot each change independently and measure cost per resolved conversation, p50/p95 latency, escalation rate and safety errors. Safety and accuracy are release gates.

## 2. To fine-tune or not?

| Approach | Benefits | Limitations |
|---|---|---|
| Prompt engineering + RAG | Policy remains external, inspectable and updateable; citations can trace answers to current clauses | Retrieval can miss clauses; prompts consume tokens; requires thresholds and evaluation |
| Supervised fine-tuning (SFT) | Can improve consistent triage, response format, language style and escalation patterns | Needs many reviewed examples; policy changes can make learned behaviour stale; risks memorising sensitive data |
| LoRA / parameter-efficient fine-tuning | Lower compute/storage than updating all model weights; adapts narrow behaviours | Still requires curated data and evaluation; does not create a live authoritative policy source |

For a feasibility pilot, target at least 500–1,000 carefully reviewed examples across six triage categories, English and Luganda-English, paraphrases, safe refusals, ambiguous cases and tool decisions. This is a proposed starting dataset, not a universal minimum. Production use likely requires several thousand diverse examples, independent annotation review and held-out tests. Remove or irreversibly anonymise personal data; never train on PINs or passwords.

LMS policies, rates and fees can change. RAG is better suited because authorised staff can update a clause and re-index it without retraining. Fine-tuning has data preparation, annotation, training, evaluation and repeat costs. LoRA reduces compute but not the data and governance work. Fine-tuning does not guarantee hallucinations stop: the model can still produce unsupported rates. Keep authoritative values in retrieved policy and use deterministic tools for arithmetic.

**Recommendation:** retain prompt engineering + RAG + deterministic tools. Consider SFT/LoRA only if evaluation identifies persistent style, classification or routing errors that prompts and examples cannot economically fix. Never use fine-tuning as the authoritative policy store.

## 3. Alignment: RLHF in plain language

A typical RLHF pipeline begins with supervised fine-tuning (SFT) on examples of desirable responses. Human preference comparisons are then used to train a reward model that estimates which responses people prefer. An optimisation method such as Proximal Policy Optimization (PPO) can update the model to favour responses that score well under that reward signal while remaining close to the supervised model. This contributes to helpful, honest and harmless behaviour, but does not make the model aware of LMS policy or guarantee compliance.

We still enforce **account-holder verification before disclosure**, prompt-injection resistance, policy-clause citations and human escalation through LMS-specific prompts and tools.

*This describes the general SFT → reward model → PPO teaching sequence. It is not a claim that every training stage or exact algorithm used for the hosted model has been publicly disclosed.*