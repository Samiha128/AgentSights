"""python samples/eval_sentiment.py — kay9is model dyal sentiment b labels li ktbnahom b ydna f *.truth.json.

Kan3tiw l model TEXT dyal truth (machi dyal Whisper): hakka kan9iso model bohdo, bla ma yt3ddb b ghalatat dyal transcription.
Kat3ti: accuracy, confusion matrix (chno khlt m3a chno), w l jomal lli ghalat fihom model.
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ai import sentiment
from ai.contract import Turn

here = Path(__file__).parent
rows = []  # (sample, text, label sa7i7, label model, score)
for path in sorted(here.glob("*.truth.json")):
    customer = [t for t in json.loads(path.read_text(encoding="utf-8"))["turns"] if t["speaker"] == "customer"]
    turns = [Turn("customer", "customer", t["start"], t["end"], t["text"]) for t in customer]
    for t, p in zip(customer, sentiment.classify_turns(turns)):
        rows.append((path.name.removesuffix(".truth.json"), t["text"], t["sentiment"], p["label"], p["score"]))

correct = sum(1 for r in rows if r[2] == r[3])
print(f"model={sentiment.DEFAULT_MODEL}")
print(f"accuracy: {correct}/{len(rows)} = {correct / len(rows):.0%}\n")

pairs = Counter((r[2], r[3]) for r in rows)
print("confusion (rows = truth, cols = model):")
print(f"{'':10s}" + "".join(f"{lab:>10s}" for lab in sentiment.LABELS))
for truth in sentiment.LABELS:
    print(f"{truth:10s}" + "".join(f"{pairs[(truth, pred)]:>10d}" for pred in sentiment.LABELS))

wrong = [r for r in rows if r[2] != r[3]]
if wrong:
    print("\nghalat:")
    for sample, text, truth, pred, score in wrong:
        print(f"  [{sample}] truth={truth} model={pred} ({score:.2f})  {text}")

# Gate: f CI kan7to l-3otba f SENTIMENT_MIN_ACCURACY. Mahalliyan (bla env) ma kayn ta gate, ghir kan-chofo raqam.
minimum = float(os.getenv("SENTIMENT_MIN_ACCURACY", "0"))
if correct / len(rows) < minimum:
    sys.exit(f"\nFAIL: accuracy {correct / len(rows):.0%} is below the minimum {minimum:.0%} (SENTIMENT_MIN_ACCURACY)")
