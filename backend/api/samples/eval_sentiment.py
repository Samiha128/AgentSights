"""python samples/eval_sentiment.py [dev|test|all]  - measures the PRODUCTION sentiment model (ai.sentiment.DEFAULT_MODEL).

Same data and metrics as compare_sentiment.py (that script compares many models; this one is the quick
"is the model we ship still OK?" check, used as a CI gate). It feeds the model the clean TEXT of the labelled
customer turns, so only the model is measured, not Whisper's transcription errors.

Gate: set SENTIMENT_MIN_ACCURACY (e.g. 0.60) and the script exits with an error below it. Without it, it only prints.
"""
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("compare_sentiment", HERE / "compare_sentiment.py")
cmp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cmp)  # reuse load_eval / metrics / bootstrap instead of copying them

from ai import sentiment  # noqa: E402  (compare_sentiment already put the backend folder on sys.path)

split = sys.argv[1] if len(sys.argv) > 1 else "dev"
records = cmp.load_eval(split, None)
texts, truth = [r["text"] for r in records], [r["truth"] for r in records]

spec = sentiment.resolve_spec()
classify, info = sentiment.build_classifier(spec)
pred = [p["label"] for p in classify(texts)]

m = cmp.metrics(truth, pred)
print(f"model={spec}  dtype={info['dtype']}  split={split}  turns={len(records)}")
print(f"accuracy {m['accuracy']:.0%}   macro-F1 {m['macro_f1']:.0%}   negative recall {m['negative_recall']:.0%}\n")

print("confusion (rows = truth, cols = model):")
print(f"{'':10s}" + "".join(f"{lab:>10s}" for lab in sentiment.LABELS))
for t in sentiment.LABELS:
    print(f"{t:10s}" + "".join(f"{sum(a == t and b == p for a, b in zip(truth, pred)):>10d}" for p in sentiment.LABELS))

wrong = [(r, p) for r, p in zip(records, pred) if r["truth"] != p]
if wrong:
    print(f"\nmistakes ({len(wrong)}):")
    for r, p in wrong:
        print(f"  [{r['sample']}] truth={r['truth']} model={p}  {r['text']}")

minimum = float(os.getenv("SENTIMENT_MIN_ACCURACY", "0"))
if m["accuracy"] < minimum:
    sys.exit(f"\nFAIL: accuracy {m['accuracy']:.0%} is below the minimum {minimum:.0%} (SENTIMENT_MIN_ACCURACY)")
