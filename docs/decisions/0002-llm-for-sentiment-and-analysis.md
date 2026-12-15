# 0002. Hosted LLM as the primary sentiment judge, local model as fallback

- **Status:** Accepted for the demo/portfolio (2026-12-15)
- **Date:** 2026-12-15
- **Deciders:** project owner

## Context

ADR 0001 chose a small local zero-shot model (65 % on our dev set). Its mistakes were systematic: sarcasm read at face
value (14 %) and plain requests read as positive or negative. The dashboard also needs a summary, intent, resolution,
strengths, improvements and recommendations per call, which a classifier cannot produce. A hosted LLM (OpenAI-compatible
API, Groq free tier) can do both.

## Options

| Option | Quality (dev, 88 turns) | Cost / speed | Notes |
|---|---|---|---|
| Local zero-shot (0001) | 65 % [55-75] | free, ~30-60 ms/turn on CPU | Works offline. |
| Hosted LLM `openai/gpt-oss-120b` | **98 % [94-100]** | free tier; ~2.7 s/turn on first call, then cached | Needs key + internet; text leaves the machine. |
| Always `negative` baseline | 43 % [33-53] | - | Reference only. |

Per kind of turn: sarcasm 14 % -> 100 %, mixed 40 % -> 80 %, plain 70 % -> 100 %. The two LLM mistakes (`t089`, `t093`)
are both turns whose label is arguable.

## Decision

- `SENTIMENT_MODEL=auto` (default): use the LLM when `LLM_API_KEY` is set, otherwise the local model.
  A missing key, no internet or an exhausted quota must degrade the quality, never break the pipeline.
- The call-level analysis (summary, intent, resolution, rubric with evidence, strengths, improvements, coaching) is a
  separate optional stage `llm`, validated by Pydantic, cached, with retry/backoff and one repair attempt.
- Provider and model are configuration (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), never code.

## Honest limits (to repeat in the README)

- **The 98 % is probably optimistic.** The eval turns and their labels were written by an LLM and no human has reviewed
  them (0/88). An LLM judging LLM-written, LLM-labelled text can share the writer's idea of "sarcastic". Human review of
  the labels, and one run on the untouched `test` split, come before quoting the number anywhere.
- Only sentiment is measured against ground truth. Summary, strengths and coaching are checked by schema validity and
  by "is every quoted piece of evidence really in the transcript"; their usefulness needs human review.
- Latency (seconds per call) and a free-tier rate limit make this a background job, not an interactive feature.
- Transcripts are sent to a third party. Fine for synthetic demo data; a real deployment needs a data agreement or a
  self-hosted model.

## When to revisit

- Labels are human-reviewed and the benchmark is re-run on dev and, once, on test.
- A real call dataset exists, or the free tier changes.
