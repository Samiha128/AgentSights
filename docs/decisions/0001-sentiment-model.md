# 0001. Model for per-turn customer sentiment

- **Status:** Accepted as the local FALLBACK (2026-12-15). The primary model is now the LLM: see 0002.
- **Date:** 2026-12-15
- **Deciders:** project owner

## Context

The dashboard shows how each customer felt during a call and whether the call got better or worse
(`overall` and `trajectory` in `ai/sentiment.py`). A small classifier labels every customer turn
as `negative`, `neutral` or `positive`, and a rule-based summary turns those labels into the call-level result.

The first model we tried (`lxyuan/distilbert-base-multilingual-cased-sentiments-student`) scored **7/12 = 58 %**
on our hand-labelled customer turns. Always answering `negative` scores 50 % on the same turns, and the 95 % bootstrap
interval of both is roughly 25-90 %. Today we cannot say that the model is better than the baseline.

Typical mistakes: politeness read as satisfaction ("Thank you. The charges were both on the third...") and sarcasm
("Thanks for nothing."). Public sentiment models are trained on tweets and product reviews, where "thank you" really
means "happy". We found no trustworthy public model trained on call-centre transcripts: that data is private.

## Decision drivers

Hard constraints (an option that fails one is out):
- Runs on a laptop CPU, model file under about 700 MB.
- Loads with `torch 2.5.1`, so weights must be available as `safetensors`
  (newer `transformers` refuse to unpickle `.bin` files with older torch; pyannote pins our torch version).
- A licence that allows use in the project.
- English text.

Preferences:
- Best recall on `negative` (missing an angry customer is the costly mistake), then macro-F1.
- Robust to ASR mistakes: the model sees Whisper's text, not clean text.
- Fast: a few hundred ms per call at most.

## Options considered

Facts below were read from each model's HuggingFace page (files tab and model card), not from memory.

| Option | Size | safetensors | Licence | Note |
|---|---|---|---|---|
| `lxyuan/distilbert-base-multilingual-cased-sentiments-student` | ~540 MB | yes | Apache-2.0 | Current baseline. Student distilled from a zero-shot NLI model; 3 labels. |
| `nlptown/bert-base-multilingual-uncased-sentiment` | 669 MB | yes | MIT | 1-5 stars, trained on product reviews; mapped 1-2 / 3 / 4-5. |
| `MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33` | 142 MB | yes | MIT | Zero-shot: we describe labels in words, which adapts it to calls without training. |
| `j-hartmann/emotion-english-distilroberta-base` | 329 MB | **no** | not stated | 7 emotions; trained on six datasets including TV dialogue (MELD); 66 % on its own 7-class test. Needs a one-off safetensors conversion. |
| `cardiffnlp/twitter-roberta-base-sentiment-latest` | ~500 MB | **no** | not checked | Tweets. Same conversion needed. |
| `cardiffnlp/twitter-xlm-roberta-base-sentiment` | 2.2 GB | **no** | not stated | Too large. Out. |
| LLM, zero-shot (planned for Phase 2, OpenAI-compatible API) | none locally | n/a | API terms | Understands context and sarcasm; costs quota and latency, and sends text to a third party. Upper bound to compare against. |

## Evidence

- Current: `samples/eval_sentiment.py` -> 7/12 on 12 customer turns.
- Benchmark: `python samples/compare_sentiment.py ...` writes `benchmarks/sentiment/<date>-<split>.json` with metrics,
  95 % confidence intervals, accuracy per kind of turn, latency and every mistake.
- Eval set: 111 labelled customer turns (88 dev, 23 test): 12 from the audio samples and 99 text-only turns in
  `samples/sentiment_turns.json`, with sarcasm, polite-but-unhappy, mixed, very short and ASR-style turns.
  Labelling rules: `samples/LABELING_GUIDELINE.md`.
- Limits to keep in mind: the text-only turns were **written by an LLM and their labels are not yet reviewed by a human**
  (the benchmark prints how many are), and the 23-turn test split is small. The final choice is measured once on `test`,
  and a gap smaller than the confidence interval is not a difference.

## Decision

Use the zero-shot model `MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33`
(spec `zeroshot:MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33`, set in `ai/sentiment.py`, overridable with `SENTIMENT_MODEL`).

Measured on the dev split (88 turns, labels not yet human-reviewed), 95 % bootstrap intervals in brackets:

| | accuracy | macro-F1 | recall of `negative` |
|---|---|---|---|
| always `negative` (baseline) | 43 % [33-53] | 20 % | - |
| `lxyuan/...` (previous default) | 47 % [35-57] | 41 % [31-50] | 47 % |
| **zero-shot xsmall (chosen)** | **65 % [55-75]** | **62 % [51-72]** | **71 % [56-85]** |

It is the only candidate whose interval is clearly above the baseline. By kind of turn: ASR-style 86 %, plain 70 %,
polite-but-unhappy 67 %, short 67 %, mixed 40 %, **sarcasm 14 %**.

This is a demo/portfolio project, so "good enough and honestly measured" is the bar, not production quality.

## Known limits (stated in the README, not hidden)

- Sarcasm is read at face value (14 %). The LLM stage (Phase 2) is expected to fix it.
- "Calm and neutral" is a weak label: plain requests are sometimes read as positive or negative.
- Speed was not resolved: about 2-3 s per turn on CPU in our Docker run (the checkpoint is stored in float16;
  we now force float32). Acceptable for a background Celery job, not for interactive use.
- Labels are LLM-written and unreviewed; the test split was not used yet. Numbers can move after the review.

## Consequences

- Sentiment per turn is a cheap signal for the trajectory, not ground truth. The call-level verdict
  (resolved or not, overall mood) will come from the LLM stage, and the two will be compared on the same eval set.
- Whatever we pick, the model id and revision are configuration (`SENTIMENT_MODEL`), not code.

## When to revisit

- A human has reviewed the labels and the benchmark has been run on dev and, once, on test.
- The LLM stage exists and can be compared on the same turns.
- A model trained on real support dialogue with a usable licence appears.
