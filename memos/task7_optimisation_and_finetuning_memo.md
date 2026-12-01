# MEMORANDUM

**To:** Board, Lakeview Members SACCO  
**From:** Prompt Engineering Project Team  
**Date:** 1 December 2026  
**Subject:** Optimising LMS Assist and whether to fine-tune

## Executive recommendation

Retain prompt engineering, retrieval-augmented generation (RAG) and deterministic tools as the primary design. Pilot prompt caching, concise retrieval, output limits and risk-based model routing. Do not fine-tune the policy manual into model weights: the manual is the authoritative, changing source and should remain retrievable and auditable.

## 1. Cost and latency

Task 5 uses **gpt-5.4-mini**. OpenAI's official model page lists standard API rates of **$0.75 per million input tokens**, **$4.50 per million output tokens**, and **$0.075 per million cached input tokens**. Rates checked **1 December 2026**: https://developers.openai.com/api/docs/models/gpt-5.4-mini

The repository now contains token-usage records from 15 evaluation cases for each of prompt versions v1, v2 and v3. These are measured evaluation-run tokens, not a representative sample of live member conversations, and no request-duration traces are available; therefore this is an evaluation-set cost observation, not a production forecast. For v3, the 15 cases used 57,054 input tokens and 1,919 output tokens across 25 model calls, averaging 3,803.6 input and 127.9 output tokens per case. At the published standard rates, this corresponds to approximately $0.0514 for the 15-case v3 run, or $0.00343 per evaluation case. A simple 3,000-conversation projection at that same average would be approximately $10.29/month, but must be treated as a preliminary projection because the evaluation set is not a representative workload and cached-token billing, tool costs, retries and traffic mix may differ. Record request start/end times in a live pilot to calculate p50 and p95 latency; no empirical latency figure is claimed here.

For 3,000 conversations/month:

Monthly cost (USD) = (3,000 × average input tokens ÷ 1,000,000 × $0.75) + (3,000 × average output tokens ÷ 1,000,000 × $4.50).

**Separate planning scenario:** at 1,000 input and 300 output tokens per conversation, 3,000 conversations cost **$6.30/month** before tools, retries, taxes or other fees. The current v3 evaluation-set observation projects to approximately **$10.29/month** at 3,000 conversations, but this is not yet a reliable production estimate. Collect at least 30–50 representative member conversations, report mean and median token usage by request type, and account for cached input tokens before setting an operating budget.

### Optimisations to pilot

| Optimisation | Expected effect | Planning estimate (not measured) |
|---|---|---:|
| Prompt caching | Reuse the stable system prompt/tool prefix; keep member-specific data out of shared application caches. OpenAI caching is automatic for eligible repeated prefixes. | Up to 90% lower price on cached input tokens; only the cached portion benefits |
| Trim history and retrieval | Retrieve only relevant clauses; remove redundant history and use compact summaries. | 15–30% fewer input tokens |
| Risk-based model routing | Route greetings/simple FAQs to a smaller model; keep account, loan calculations, complaints and uncertain cases on the primary model or human path. | 20–40% overall spend reduction if 50–70% of traffic qualifies |
| Output limits | Use concise response formats and appropriate output budgets. | 10–25% fewer output tokens |

These figures are hypotheses, not guaranteed or additive savings. Measure cost per resolved conversation, p50/p95 latency, escalation rate and safety errors in a controlled pilot. Accuracy, privacy and safe escalation are release gates.

## 2. To fine-tune or not?

| Approach | Suitability for LMS |
|---|---|
| Prompt engineering + RAG | Best fit for policy facts: clauses remain external, inspectable and updateable. Retrieval can still miss relevant clauses, so test retrieval and use clause citations. |
| Supervised fine-tuning (SFT) | May improve consistent triage, response format, language style and tool-selection behaviour. It is not a reliable store for changing rates and limits. |
| LoRA / parameter-efficient fine-tuning | Adapts selected model parameters with less compute/storage than full fine-tuning, but still needs curated examples, validation and governance. |

Policies and fees may change; a policy update should be made in the knowledge base and re-indexed, not embedded in model weights. A feasibility dataset should start with **500–1,000 reviewed examples** across the six triage categories, English, Luganda-English, paraphrases, ambiguous cases, safe refusals and tool decisions. This is a proposed starting point, not a universal minimum; production would require several thousand diverse examples, independent annotation checks and held-out evaluation. Exclude PINs, passwords and unnecessary personal data.

Fine-tuning requires data preparation, annotation, training, evaluation and repeat work when policies change. LoRA reduces compute but not data-governance costs. Fine-tuning does **not** stop hallucinated interest rates: models can still generate unsupported values. Keep policy values in RAG and calculations in deterministic tools. Monitor for catastrophic forgetting with held-out tests of previously reliable tasks after every update.

**Recommendation:** retain prompt engineering + RAG + deterministic tools. Consider SFT/LoRA only if evaluation reveals persistent style, classification or routing errors that prompts and examples cannot economically fix. Never use fine-tuning as the authoritative policy source.

## 3. Alignment: RLHF

In the general RLHF teaching pipeline, supervised fine-tuning (SFT) first teaches the model from examples of desirable responses. Human preference comparisons train a reward model to estimate which responses people prefer. An optimisation method such as Proximal Policy Optimisation (PPO) then updates the model to favour responses with higher reward while constraining how far it moves from the supervised model. This can encourage helpful, honest and harmless behaviour, but it does not give a model knowledge of LMS policy or guarantee compliance. This is a general explanation of SFT → reward model → PPO, not a claim that every training detail of the hosted model is public.

One LMS-specific behaviour still enforced by our own prompt and tools is **never disclosing an account balance until both the member number and registered phone's last four digits are verified** (A8.1–A8.3).

*Prepared for the fictional LMS prototype. Cost scenario values are illustrative until actual usage is measured.*
