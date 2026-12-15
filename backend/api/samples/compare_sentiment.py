"""
python samples/compare_sentiment.py [spec ...]   -> kay9arn bin models dyal sentiment 3la nfs data, nfs metrics.

Spec = "<noo3>:<hf_id>". L noo3 kay7ddid kifach n7wlo output dyal model l 3 labels dyalna (negative/neutral/positive):
  classifier:<id>   model li deja kay3ti positive/neutral/negative
  emotion:<id>      model dyal emotions (anger, joy...)  -> anger/disgust/fear/sadness = negative, joy = positive, ba9i = neutral
  stars:<id>        model dyal 1-5 stars                 -> 1-2 = negative, 3 = neutral, 4-5 = positive
  zeroshot:<id>     model NLI: kan3tiw l-labels b kalimat dyalna ("The customer is angry or frustrated") bla training

Mthal:
  python samples/compare_sentiment.py classifier:lxyuan/distilbert-base-multilingual-cased-sentiments-student \\
      zeroshot:MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33

Kol model kay-t-testa f try/except: ila wa7ed fchel (mthal ma3ndouch safetensors), kaytb3 l ba9i.
"""
import json
import sys
import time
from pathlib import Path

LABELS = ("negative", "neutral", "positive")

EMOTION_MAP = {"anger": "negative", "disgust": "negative", "fear": "negative", "sadness": "negative",
               "joy": "positive", "surprise": "neutral", "neutral": "neutral"}

# Zero-shot: kanktbo l-labels b kalimat dyal domaine dyalna. Hadi hiya "domain adaptation" bla training.
ZEROSHOT_LABELS = {
    "angry or frustrated": "negative",
    "satisfied or happy": "positive",
    "calm and neutral": "neutral",
}
ZEROSHOT_TEMPLATE = "The customer is {}."


# ── Logic sarf (kayt-ktbar b tests, bla model) ─────────────────────────────────

def map_emotion(label: str) -> str:
    return EMOTION_MAP.get(label.lower(), "neutral")


def map_stars(label: str) -> str:
    stars = int(label.split()[0])  # "4 stars" -> 4
    return "negative" if stars <= 2 else "neutral" if stars == 3 else "positive"


def map_classifier(label: str) -> str:
    label = label.lower()
    return label if label in LABELS else "neutral"


def metrics(truth: list[str], pred: list[str]) -> dict:
    """accuracy + macro-F1 + recall dyal negative (mn kol customer ghadban 7a9i9i, ch7al lqina?)."""
    def f1(label):
        tp = sum(t == label and p == label for t, p in zip(truth, pred))
        fp = sum(t != label and p == label for t, p in zip(truth, pred))
        fn = sum(t == label and p != label for t, p in zip(truth, pred))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        return (2 * precision * recall / (precision + recall) if precision + recall else 0.0), recall

    per_label = {lab: f1(lab) for lab in LABELS}
    return {
        "accuracy": sum(t == p for t, p in zip(truth, pred)) / len(truth),
        "macro_f1": sum(v[0] for v in per_label.values()) / len(LABELS),
        "negative_recall": per_label["negative"][1],
    }


# ── Runners (kay7mlo models, ma kankhtbrouhomch f tests) ──────────────────────────

def _run_pipeline(spec_kind: str, model_id: str, texts: list[str]) -> list[str]:
    from transformers import pipeline

    if spec_kind == "zeroshot":
        clf = pipeline("zero-shot-classification", model=model_id, device=-1)
        phrases = list(ZEROSHOT_LABELS)
        out = clf(texts, candidate_labels=phrases, hypothesis_template=ZEROSHOT_TEMPLATE)
        out = out if isinstance(out, list) else [out]
        return [ZEROSHOT_LABELS[o["labels"][0]] for o in out]  # labels mrttbin mn l-akbar score

    clf = pipeline("text-classification", model=model_id, device=-1, truncation=True, max_length=512,
                   model_kwargs={"use_safetensors": True})
    to_label = {"classifier": map_classifier, "emotion": map_emotion, "stars": map_stars}[spec_kind]
    return [to_label(o["label"]) for o in clf(texts)]


def load_eval() -> tuple[list[str], list[str]]:
    texts, truth = [], []
    for path in sorted(Path(__file__).parent.glob("*.truth.json")):
        for turn in json.loads(path.read_text(encoding="utf-8"))["turns"]:
            if turn["speaker"] == "customer":
                texts.append(turn["text"])
                truth.append(turn["sentiment"])
    return texts, truth


def main(specs: list[str]) -> None:
    texts, truth = load_eval()
    rows = []

    # Baselines mqashrin: bla hom, ma n3rfoch chnou kay3ni "58%".
    majority = max(LABELS, key=truth.count)
    rows.append((f"baseline: always {majority}", metrics(truth, [majority] * len(truth)), None, ""))

    for spec in specs:
        kind, _, model_id = spec.partition(":")
        t0 = time.monotonic()
        try:
            pred = _run_pipeline(kind, model_id, texts)
        except Exception as exc:  # model wa7ed fchel ma ykhllich l-ba9i y-t-sqt
            rows.append((spec, None, None, f"FAILED: {type(exc).__name__}: {str(exc).splitlines()[0][:120]}"))
            continue
        rows.append((spec, metrics(truth, pred), (time.monotonic() - t0) / len(texts), ""))

    print(f"eval set: {len(texts)} customer turns  ({', '.join(f'{truth.count(l)} {l}' for l in LABELS)})\n")
    print(f"{'model':70s} {'acc':>5s} {'macroF1':>8s} {'neg.recall':>11s} {'s/turn*':>7s}")
    for name, m, per_turn, note in rows:
        if m is None:
            print(f"{name:70s} {note}")
        else:
            speed = "" if per_turn is None else f"{per_turn:.2f}"
            print(f"{name:70s} {m['accuracy']:5.0%} {m['macro_f1']:8.2f} {m['negative_recall']:11.0%} {speed:>7s}")
    print("\n* s/turn kayhsb 7ta t7mil dyal model (awl mra kayt-nzzl, donc 3awd tkhdm l-eval bach tchouf sor3a s7i7a).")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
