"""
Sentiment dyal kol turn + résumé dyal call (trajectory).

Had module 3la tlat tbaq9at, kol wa7da katkhtbar wa7dha:
  1) _load()            -> kat7ml model mn HuggingFace (l partie tqila, lli ma kankhtbrouhach f tests)
  2) classify_turns()   -> katakhod turns w classifier, w katrja3 label + score l kol turn
  3) summarize()        -> 7sab sarf (bla AI): sentiment global + trajectory dyal customer

L classifier howa ghir "callable": list[str] -> list[{"label", "score"}] (nafs format dyal HF pipeline).
F tests kan3tiwh classifier mzyf (fake), w f prod kan3tiwh model l7a9i9i. Hadi smitha dependency injection.
"""
import os
from functools import lru_cache
from typing import Callable

from .contract import Turn

# Model 3-classes (positive/neutral/negative), kaydor 3la CPU. Mmkn nbdlouh mn .env bla ma nms code.
# 3lach had model: fih weights b format safetensors (cardiffnlp/twitter-roberta-... ma fihch, w torch 2.5.1 dyal Docker
# ma kay9drch y7ml .bin), w labels dyalo b nafs smiyat li kan3tmdo f LABELS.
DEFAULT_MODEL = os.getenv("SENTIMENT_MODEL", "lxyuan/distilbert-base-multilingual-cased-sentiments-student")

LABELS = ("negative", "neutral", "positive")
SIGN = {"negative": -1.0, "neutral": 0.0, "positive": 1.0}

# ── Ta3tibat (qrarat business: tbdlo mn hna w machi mn wst l code) ──
# Moyenne dyal customer l7ad hada = positive wla negative. Ta7t mno = neutral.
OVERALL_THRESHOLD = 0.25
# Far9 bin nss lwl w nss tani dyal customer l7ad hada = "improved" wla "worsened".
TRAJECTORY_THRESHOLD = 0.3

Classifier = Callable[[list[str]], list[dict]]


@lru_cache(maxsize=1)
def _load(model_name: str = DEFAULT_MODEL) -> Classifier:
    """
    T7mil l model tqil (thawani w ~500MB), donc kan7mlouh mra wa7da l kol process dyal worker w n3awdo nsta3mlouh,
    b7al Whisper. Import tqil m'akhar: ma kan7mlouch transformers/torch ila ma b9inach 7tajin.
    """
    from transformers import pipeline

    # use_safetensors=True: kan7mlou ghir weights b format safetensors (amin). Format .bin (pickle) transformers jdida
    # katrfdu ila torch < 2.6, w Docker 3ndna torch 2.5.1 (mthbbt 3la qsd 7it pyannote 7ssas l version).
    return pipeline(
        "text-classification", model=model_name, device=-1, truncation=True, max_length=512,
        model_kwargs={"use_safetensors": True},
    )


def classify_turns(turns: list[Turn], classifier: Classifier | None = None) -> list[dict]:
    """
    Kol turn kayakhod label + score (0..1 = chhal model m2akkd).
    Kanb3tou ga3 les textes l model f appel wa7ed (batch): a-sra3 b bzzaf mn appel l kol jomla.
    """
    if not turns:
        return []
    classifier = classifier or _load()
    predictions = classifier([t.text for t in turns])
    out = []
    for index, (turn, pred) in enumerate(zip(turns, predictions)):
        label = str(pred["label"]).lower()
        if label not in SIGN:  # model b label ma n3rfoh: 7sn mn nkhmmnou, nkhlliwha neutral w nbanouha
            label = "neutral"
        out.append({"index": index, "role": turn.role, "label": label, "score": round(float(pred["score"]), 3)})
    return out


def _value(item: dict) -> float:
    """label + score -> raqm bin -1 w +1. "negative b 90%" = -0.9 ; "neutral" = 0 dima."""
    return SIGN[item["label"]] * item["score"]


def _label_from(mean: float) -> str:
    if mean >= OVERALL_THRESHOLD:
        return "positive"
    if mean <= -OVERALL_THRESHOLD:
        return "negative"
    return "neutral"


def summarize(per_turn: list[dict]) -> dict:
    """
    Résumé 3la customer bohdo (howa lli kan9ssdo b "chno kan chu3ouro"; agent kaygoul "I understand" b tari9a mhaniya).
      overall    : positive/neutral/negative (moyenne dyal kol turns dyal customer)
      trajectory : improved / stable / worsened  (nss lwl dyal mkalma vs nss tani)
      unknown    : ila ma kayn ta customer turn
    """
    customer = [p for p in per_turn if p["role"] == "customer"]
    if not customer:
        return {"overall": "unknown", "score": 0.0, "trajectory": "unknown", "first_half": None, "second_half": None,
                "negative_turns": 0, "customer_turns": 0}

    values = [_value(p) for p in customer]
    mean = sum(values) / len(values)

    # Trajectory: kan9ssmo turns l 9ismin. Ila kan 3ndna turn wa7ed, ma 3ndna ma n9arno: "stable".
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
    """L point d'entrée li kay3ayt 3lih pipeline: kol l7sab f 7ta tswira wa7da."""
    per_turn = classify_turns(turns, classifier)
    return {"turns": per_turn, "summary": summarize(per_turn)}
