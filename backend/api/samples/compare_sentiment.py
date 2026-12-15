"""
Sentiment model benchmark: runs several models on the same labelled customer turns and compares them.

    python samples/compare_sentiment.py SPEC [SPEC ...] [--split dev|test|all] [--asr] [--no-save]

A SPEC is "<kind>:<huggingface id>[@<revision>]". The kind says how to map the model's output to our
three labels (negative / neutral / positive):

    classifier:<id>   model already outputs positive / neutral / negative
    emotion:<id>      emotion model: anger, disgust, fear, sadness -> negative; joy -> positive; the rest -> neutral
    stars:<id>        1-5 stars: 1-2 -> negative, 3 -> neutral, 4-5 -> positive
    zeroshot:<id>     NLI zero-shot: we describe the labels in words ("The customer is angry or frustrated")
    llm:<model>       a hosted LLM judges each turn alone (needs LLM_API_KEY in .env; answers are cached on disk)

    @<revision> pins the model to an exact commit of its HuggingFace repo, so the numbers stay reproducible
    even if the author later updates the model. Example:
    classifier:lxyuan/distilbert-base-multilingual-cased-sentiments-student@<commit-sha>

What a senior would want from a benchmark, and where it is here:
    * same data, same metrics, same seed for every model        -> one script, fixed bootstrap seed
    * more than accuracy                                        -> macro-F1, recall of the negative class
    * honesty about small samples                               -> 95% bootstrap confidence intervals
    * dev/test split                                            -> --split (a turn can carry "split": "dev" | "test")
    * speed and cost, not only quality                          -> load time and ms per turn, reported separately
    * look at the mistakes                                      -> every wrong prediction is listed, and accuracy per kind of turn
    * know where the labels come from                           -> the report says how many labels a human has reviewed
    * robustness to ASR errors                                  -> --asr uses Whisper's text instead of the clean text
    * results you can compare over time                         -> saved as JSON with the git commit and a hash of the eval set
A model that fails (for example because it ships no safetensors) is reported and the others still run.
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
# One source of truth: the benchmark evaluates exactly the code and mappings that production uses.
from ai.sentiment import (EMOTION_MAP, LABELS, ZEROSHOT_LABELS, ZEROSHOT_TEMPLATE, build_classifier,  # noqa: E402,F401
                          map_classifier, map_emotion, map_stars)
TEXT_DATASET = HERE / "sentiment_turns.json"  # text-only turns (no audio); see LABELING_GUIDELINE.md

BOOTSTRAP_SAMPLES = 1000
BATCH_SIZE = 8
BOOTSTRAP_SEED = 0  # fixed: running the benchmark twice must give the same intervals


# ── Pure logic (unit-tested without any model) ────────────────────────────────

def metrics(truth: list[str], pred: list[str]) -> dict:
    """Accuracy, macro-F1, and the recall of 'negative' (of the customers who really were angry, how many did we find?)."""
    def f1_and_recall(label):
        tp = sum(t == label and p == label for t, p in zip(truth, pred))
        fp = sum(t != label and p == label for t, p in zip(truth, pred))
        fn = sum(t == label and p != label for t, p in zip(truth, pred))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        return (2 * precision * recall / (precision + recall) if precision + recall else 0.0), recall

    per_label = {lab: f1_and_recall(lab) for lab in LABELS}
    return {
        "accuracy": sum(t == p for t, p in zip(truth, pred)) / len(truth),
        "macro_f1": sum(v[0] for v in per_label.values()) / len(LABELS),
        "negative_recall": per_label["negative"][1],
    }


def bootstrap_ci(truth: list[str], pred: list[str], samples: int = BOOTSTRAP_SAMPLES, seed: int = BOOTSTRAP_SEED) -> dict:
    """
    95% confidence interval for every metric. We resample the evaluation turns with replacement and recompute the
    metrics each time; the 2.5th and 97.5th percentiles say how much the number could move with different data.
    With 12 turns the interval is huge - that is the point: it stops us from reading noise as a difference.
    """
    rng = random.Random(seed)
    n = len(truth)
    runs = []
    for _ in range(samples):
        idx = [rng.randrange(n) for _ in range(n)]
        runs.append(metrics([truth[i] for i in idx], [pred[i] for i in idx]))
    out = {}
    for key in ("accuracy", "macro_f1", "negative_recall"):
        values = sorted(r[key] for r in runs)
        out[key] = (values[int(0.025 * samples)], values[int(0.975 * samples) - 1])
    return out


def words_in_span(words: list[dict], start: float, end: float) -> str:
    """The ASR words whose middle falls inside [start, end] - how we cut Whisper's text into the same turns as the truth."""
    return " ".join(w["text"] for w in words if start <= (w["start"] + w["end"]) / 2 <= end).strip()


def select_split(records: list[dict], split: str) -> list[dict]:
    """Turns without a "split" count as dev: nothing is hidden until someone deliberately marks a test set."""
    if split == "all":
        return records
    return [r for r in records if r["split"] == split]


def by_kind(records: list[dict], pred: list[str]) -> dict:
    """Accuracy per kind of turn (plain, sarcasm, polite_negative, mixed, short, asr_style): shows WHERE a model fails."""
    out = {}
    for kind in sorted({r["kind"] for r in records}):
        pairs = [(r["truth"], p) for r, p in zip(records, pred) if r["kind"] == kind]
        out[kind] = {"turns": len(pairs), "accuracy": sum(t == p for t, p in pairs) / len(pairs)}
    return out


# ── Data ──────────────────────────────────────────────────────────────────────

def load_eval(split: str = "dev", asr_words: dict | None = None) -> list[dict]:
    """
    One record per labelled customer turn: {sample, text, truth, split, kind, reviewed}.
    Two sources: the audio samples (*.truth.json) and the text-only dataset (sentiment_turns.json).
    asr_words: {sample name: [{"text", "start", "end"}]} - when given, the text is what Whisper heard, not the script.
    Text-only turns have no audio, so they are left out in that mode.
    """
    records = []
    for path in sorted(HERE.glob("*.truth.json")):
        sample = path.name.removesuffix(".truth.json")
        for turn in json.loads(path.read_text(encoding="utf-8"))["turns"]:
            if turn["speaker"] != "customer":
                continue
            text = turn["text"]
            if asr_words is not None:
                text = words_in_span(asr_words[sample], turn["start"], turn["end"])
            records.append({"sample": sample, "text": text, "truth": turn["sentiment"], "split": turn.get("split", "dev"),
                            "kind": "plain", "reviewed": bool(turn.get("reviewed", False))})
    if asr_words is None and TEXT_DATASET.exists():
        for turn in json.loads(TEXT_DATASET.read_text(encoding="utf-8"))["turns"]:
            records.append({"sample": turn["id"], "text": turn["text"], "truth": turn["sentiment"], "split": turn["split"],
                            "kind": turn["kind"], "reviewed": bool(turn["reviewed"])})
    return select_split(records, split)


def eval_set_fingerprint() -> str:
    """A hash of the truth files: two result files with the same hash were measured on the same data."""
    digest = hashlib.sha256()
    for path in sorted(HERE.glob("*.truth.json")) + [TEXT_DATASET]:
        if path.exists():
            digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=HERE, timeout=5).stdout.strip() or None
    except Exception:
        return None


# ── Models (loaded lazily: the tests never import torch) ─────────────────────────

def transcribe_samples() -> dict:
    """Whisper on every sample wav: the text the real pipeline would hand to the sentiment stage."""
    from ai import transcription

    out = {}
    for wav in sorted(HERE.glob("*.wav")):
        transcript = transcription.transcribe(str(wav))
        out[wav.stem] = [{"text": w.text, "start": w.start, "end": w.end} for s in transcript.segments for w in s.words]
    return out


def run_model(spec: str, texts: list[str], threads: int | None = None, batch_size: int = BATCH_SIZE) -> tuple[list[str], float, float, int, str]:
    """Returns (predicted labels, seconds to load the model, seconds to classify all the texts, torch CPU threads, weights dtype)."""
    import torch

    if threads:
        torch.set_num_threads(threads)  # more threads than real CPU cores makes PyTorch SLOWER, not faster
    t0 = time.monotonic()
    classify, info = build_classifier(spec, batch_size=batch_size)
    load_s = time.monotonic() - t0

    classify(texts[:1])  # warm-up, not timed: the first call pays one-off costs that are not the model's speed
    t0 = time.monotonic()
    pred = [p["label"] for p in classify(texts)]
    return pred, load_s, time.monotonic() - t0, torch.get_num_threads(), info["dtype"]


# ── Report ────────────────────────────────────────────────────────────────────

def cpu_limit() -> str:
    """The CPU quota Docker gives the container, if any (cgroup v2). Threads above this number only fight each other."""
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        return "none" if quota == "max" else f"{int(quota) / int(period):g} CPUs"
    except Exception:
        return "unknown"


def fmt_ci(value: float, ci: tuple[float, float]) -> str:
    return f"{value:4.0%} [{ci[0]:.0%}-{ci[1]:.0%}]"


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Compare sentiment models on the labelled customer turns.")
    parser.add_argument("specs", nargs="+", help="<kind>:<huggingface id>[@<revision>]")
    parser.add_argument("--split", choices=("dev", "test", "all"), default="dev")
    parser.add_argument("--asr", action="store_true", help="evaluate on Whisper's transcripts instead of the clean text")
    parser.add_argument("--threads", type=int, default=None, help="torch CPU threads (default: torch decides). Try 1, 4, 8 if the speed looks wrong")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--no-save", action="store_true", help="do not write the JSON result file")
    args = parser.parse_args(argv)

    records = load_eval(args.split, transcribe_samples() if args.asr else None)
    if not records:
        sys.exit(f"No labelled customer turns in split '{args.split}'.")
    texts, truth = [r["text"] for r in records], [r["truth"] for r in records]
    counts = {lab: truth.count(lab) for lab in LABELS}

    results = []
    # A baseline is not optional: without "always predict the most common label" nobody can tell if 58% is good.
    majority = max(LABELS, key=truth.count)
    base_pred = [majority] * len(truth)
    results.append({"spec": f"baseline: always {majority}", "metrics": metrics(truth, base_pred),
                    "ci": bootstrap_ci(truth, base_pred), "by_kind": by_kind(records, base_pred), "errors": []})

    for spec in args.specs:
        try:
            pred, load_s, infer_s, threads, dtype = run_model(spec, texts, args.threads, args.batch_size)
        except Exception as exc:  # one broken model must not stop the others
            results.append({"spec": spec, "error": f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}"})
            continue
        results.append({
            "spec": spec,
            "metrics": metrics(truth, pred),
            "ci": bootstrap_ci(truth, pred),
            "by_kind": by_kind(records, pred),
            "load_seconds": round(load_s, 2),
            "torch_threads": threads,
            "weights_dtype": dtype,
            "ms_per_turn": round(infer_s / len(texts) * 1000, 1),
            "errors": [{"sample": r["sample"], "text": r["text"], "truth": r["truth"], "predicted": p}
                       for r, p in zip(records, pred) if r["truth"] != p],
        })

    source = "Whisper transcripts" if args.asr else "clean text"
    print(f"eval set: {len(texts)} customer turns, split={args.split}, text={source}  "
          f"({', '.join(f'{counts[l]} {l}' for l in LABELS)})")
    reviewed = sum(r["reviewed"] for r in records)
    print(f"labels reviewed by a human: {reviewed}/{len(records)}"
          + ("  <- the rest were written by an LLM: treat the numbers as provisional" if reviewed < len(records) else ""))
    print("intervals are 95% bootstrap confidence intervals: if two intervals overlap, do not call one model better.\n")
    threads = {r["torch_threads"] for r in results if "torch_threads" in r}
    if threads:
        print(f"speed: batch_size={args.batch_size}, torch CPU threads={'/'.join(map(str, sorted(threads)))}, warm-up call excluded; "
              "'load s' includes the first-time download.")
        print(f"       CPUs this process may use: {len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count()}"
              f", cgroup limit: {cpu_limit()}\n")
    for r in results:
        if "weights_dtype" in r:
            print(f"       {r['spec']}: weights in {r['weights_dtype']}")
    print(f"{'model':62s} {'accuracy':>17s} {'macro-F1':>17s} {'negative recall':>17s} {'ms/turn':>8s} {'load s':>7s}")
    for r in results:
        if "error" in r:
            print(f"{r['spec']:62s} FAILED: {r['error']}")
            continue
        m, ci = r["metrics"], r["ci"]
        print(f"{r['spec']:62s} {fmt_ci(m['accuracy'], ci['accuracy']):>17s} {fmt_ci(m['macro_f1'], ci['macro_f1']):>17s} "
              f"{fmt_ci(m['negative_recall'], ci['negative_recall']):>17s} {r.get('ms_per_turn', ''):>8} {r.get('load_seconds', ''):>7}")

    kinds = sorted({r["kind"] for r in records})
    print(f"\naccuracy by kind of turn ({', '.join(f'{k}={sum(x['kind'] == k for x in records)}' for k in kinds)}):")
    print(f"{'model':62s} " + " ".join(f"{k:>15s}" for k in kinds))
    for r in results:
        if "by_kind" in r:
            print(f"{r['spec']:62s} " + " ".join(f"{r['by_kind'][k]['accuracy']:>15.0%}" for k in kinds))

    for r in results:
        if r.get("errors"):
            print(f"\nmistakes of {r['spec']}:")
            for e in r["errors"]:
                print(f"  [{e['sample']}] truth={e['truth']} predicted={e['predicted']}  {e['text']}")

    if not args.no_save:
        out_dir = HERE.parent / "benchmarks" / "sentiment"
        name = f"{date.today().isoformat()}-{args.split}{'-asr' if args.asr else ''}.json"
        payload = {"date": date.today().isoformat(), "git_commit": git_commit(), "eval_set_sha": eval_set_fingerprint(),
                   "split": args.split, "text_source": source, "turns": len(texts), "label_counts": counts, "labels_reviewed_by_human": reviewed, "results": results}
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"\nsaved: benchmarks/sentiment/{name}")
        except OSError as exc:  # e.g. inside Docker the folder belongs to another user: the numbers above are what matters
            print(f"\nWARNING: could not save the result file ({exc.strerror}). Use --no-save, or mount a writable folder at /app/benchmarks.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
