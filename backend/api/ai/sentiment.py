"""
Per-turn sentiment + a call-level summary (trajectory).

Three layers, each testable on its own:
  1) build_classifier() / _load()  -> loads a model from HuggingFace (the heavy part; tests never touch it)
  2) classify_turns()              -> takes turns + a classifier, returns label + score per turn
  3) summarize()                   -> pure arithmetic (no AI): overall sentiment + customer trajectory

A "classifier" is just a callable: list[str] -> list[{"label", "score"}] with label in negative/neutral/positive.
Tests inject a fake one; production injects the real model. That is dependency injection.

The model is chosen by a SPEC string, `<kind>:<huggingface id>[@revision]`, so that production and the benchmark
(samples/compare_sentiment.py) share ONE definition of every model and cannot silently drift apart.
Kinds: classifier (3 labels), emotion (anger/joy/...), stars (1-5 stars), zeroshot (NLI with our own label sentences),
llm (a hosted LLM through ai/llm_client.py, e.g. `llm:llama-3.3-70b-versatile`; used by the benchmark).
A spec without a kind prefix is a plain 3-label classifier.
"""
import os
from functools import lru_cache
from typing import Callable

from .contract import Turn

# Decisions: docs/decisions/0001 (local model) and 0002 (LLM). "auto" = use the hosted LLM when LLM_API_KEY is set
# (98% on our dev set), otherwise the local zero-shot model (65%): no key, no internet or no quota must never break the
# pipeline. Set SENTIMENT_MODEL to a fixed spec to force one model.
LOCAL_FALLBACK = "zeroshot:MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33"
DEFAULT_MODEL = os.getenv("SENTIMENT_MODEL", "auto")

LABELS = ("negative", "neutral", "positive")
SIGN = {"negative": -1.0, "neutral": 0.0, "positive": 1.0}

# ── Business thresholds (tune here, not inside the code) ──
# Mean of the customer's signed scores: at or beyond +/- this value = positive / negative, otherwise neutral.
OVERALL_THRESHOLD = 0.25
# Second-half mean minus first-half mean: at or beyond +/- this value = "improved" / "worsened".
TRAJECTORY_THRESHOLD = 0.3

# ── Model-specific mappings (shared with the benchmark script) ──
EMOTION_MAP = {"anger": "negative", "disgust": "negative", "fear": "negative", "sadness": "negative",
               "joy": "positive", "surprise": "neutral", "neutral": "neutral"}

# Zero-shot: the candidate labels are sentences about OUR domain. That is the "domain adaptation" - no training involved.
ZEROSHOT_LABELS = {
    "angry or frustrated": "negative",
    "satisfied or happy": "positive",
    "calm and neutral": "neutral",
}
ZEROSHOT_TEMPLATE = "The customer is {}."

Classifier = Callable[[list[str]], list[dict]]


# ── Pure logic (unit-tested without any model) ──

def map_emotion(label: str) -> str:
    return EMOTION_MAP.get(label.lower(), "neutral")


def map_stars(label: str) -> str:
    stars = int(label.split()[0])  # "4 stars" -> 4
    return "negative" if stars <= 2 else "neutral" if stars == 3 else "positive"


def map_classifier(label: str) -> str:
    label = label.lower()
    return label if label in LABELS else "neutral"


def parse_spec(spec: str) -> tuple[str, str, str | None]:
    """'zeroshot:org/model@abc123' -> ('zeroshot', 'org/model', 'abc123'). No prefix = plain classifier."""
    kind, sep, rest = spec.partition(":")
    if not sep:
        kind, rest = "classifier", spec
    if kind not in ("classifier", "emotion", "stars", "zeroshot", "llm"):
        raise ValueError(f"Unknown model kind '{kind}' in spec '{spec}'")
    model_id, _, revision = rest.partition("@")
    return kind, model_id, revision or None


def resolve_spec(spec: str = DEFAULT_MODEL) -> str:
    """'auto' -> the LLM if a key is configured, else the local model. Anything else is returned unchanged."""
    if spec != "auto":
        return spec
    return f"llm:{os.getenv('LLM_MODEL') or 'openai/gpt-oss-120b'}" if os.getenv("LLM_API_KEY") else LOCAL_FALLBACK


def to_predictions(kind: str, raw: list[dict]) -> list[dict]:
    """
    Convert what a HuggingFace pipeline returned into [{"label", "score"}] with OUR labels.
    zeroshot raw items are {"labels": [...sorted by score...], "scores": [...]}; the others are {"label", "score"}.
    """
    if kind == "zeroshot":
        return [{"label": ZEROSHOT_LABELS[r["labels"][0]], "score": r["scores"][0]} for r in raw]
    to_label = {"classifier": map_classifier, "emotion": map_emotion, "stars": map_stars}[kind]
    return [{"label": to_label(r["label"]), "score": r["score"]} for r in raw]


# ── Model loading (heavy: imported lazily so tests and the web process never import torch) ──

def build_classifier(spec: str, batch_size: int = 8) -> tuple[Classifier, dict]:
    """Returns (classifier callable, info). info = {"dtype": ...} so a slow model can be explained instead of guessed."""
    kind, model_id, revision = parse_spec(resolve_spec(spec))
    if kind == "llm":  # remote model: no torch, no download
        from .llm_sentiment import build_llm_classifier

        return build_llm_classifier(model_id), {"dtype": "api"}

    import torch
    from transformers import pipeline

    # float32 on purpose: some checkpoints are stored in float16 (half the file size) and float16 math on a CPU is very slow.
    # use_safetensors: newer transformers refuse to torch.load() .bin files when torch < 2.6 (CVE-2025-32434).
    if kind == "zeroshot":
        pipe = pipeline("zero-shot-classification", model=model_id, revision=revision, device=-1,
                        torch_dtype=torch.float32, model_kwargs={"use_safetensors": True})

        def classify(texts: list[str]) -> list[dict]:
            out = pipe(texts, candidate_labels=list(ZEROSHOT_LABELS), hypothesis_template=ZEROSHOT_TEMPLATE, batch_size=batch_size)
            return to_predictions(kind, out if isinstance(out, list) else [out])
    else:
        pipe = pipeline("text-classification", model=model_id, revision=revision, device=-1, truncation=True, max_length=512,
                        torch_dtype=torch.float32, model_kwargs={"use_safetensors": True})

        def classify(texts: list[str]) -> list[dict]:
            return to_predictions(kind, pipe(texts, batch_size=batch_size))

    return classify, {"dtype": str(next(pipe.model.parameters()).dtype).removeprefix("torch.")}


@lru_cache(maxsize=1)
def _load(spec: str = DEFAULT_MODEL) -> Classifier:
    """
    Loads the model once per worker process and reuses it (like Whisper): loading takes seconds and hundreds of MB.
    """
    return build_classifier(spec)[0]  # build_classifier resolves "auto"


def classify_turns(turns: list[Turn], classifier: Classifier | None = None) -> list[dict]:
    """
    One label + score (0..1 = how sure the model is) per turn.
    All texts go to the model in ONE call (batch): much faster than one call per sentence.
    """
    if not turns:
        return []
    classifier = classifier or _load()
    predictions = classifier([t.text for t in turns])
    out = []
    for index, (turn, pred) in enumerate(zip(turns, predictions)):
        label = str(pred["label"]).lower()
        if label not in SIGN:  # unknown label: safer to call it neutral than to guess
            label = "neutral"
        out.append({"index": index, "role": turn.role, "label": label, "score": round(float(pred["score"]), 3)})
    return out


def _value(item: dict) -> float:
    """label + score -> a number between -1 and +1. "negative at 90%" = -0.9 ; "neutral" = 0 always."""
    return SIGN[item["label"]] * item["score"]


def _label_from(mean: float) -> str:
    if mean >= OVERALL_THRESHOLD:
        return "positive"
    if mean <= -OVERALL_THRESHOLD:
        return "negative"
    return "neutral"


def summarize(per_turn: list[dict]) -> dict:
    """
    Summary of the CUSTOMER only (the agent saying "I understand" politely tells us nothing about how the customer feels).
      overall    : positive / neutral / negative (mean of the customer's turns)
      trajectory : improved / stable / worsened (first half of the call vs second half)
      unknown    : when there is no customer turn
    """
    customer = [p for p in per_turn if p["role"] == "customer"]
    if not customer:
        return {"overall": "unknown", "score": 0.0, "trajectory": "unknown", "first_half": None, "second_half": None,
                "negative_turns": 0, "customer_turns": 0}

    values = [_value(p) for p in customer]
    mean = sum(values) / len(values)

    # With a single customer turn there is nothing to compare: "stable".
    first = second = None
    trajectory = "stable"
    if len(values) >= 2:
        mid = len(values) // 2
        first = sum(values[:mid]) / mid
        second = sum(values[mid:]) / (len(values) - mid)
        delta = second - first
        trajectory = "improved" if delta >= TRAJECTORY_THRESHOLD else "worsened" if delta <= -TRAJECTORY_THRESHOLD else "stable"

    return {
        "overall": _label_from(mean),
        "score": round(mean, 3),
        "trajectory": trajectory,
        "first_half": None if first is None else round(first, 3),
        "second_half": None if second is None else round(second, 3),
        "negative_turns": sum(1 for p in customer if p["label"] == "negative"),
        "customer_turns": len(customer),
    }


def analyze_sentiment(turns: list[Turn], classifier: Classifier | None = None) -> dict:
    """The entry point the pipeline calls: everything computed in one place."""
    per_turn = classify_turns(turns, classifier)
    return {"turns": per_turn, "summary": summarize(per_turn)}
