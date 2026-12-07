"""python samples/eval_transcription.py [model]  — يقيس WER وسرعة النسخ على العينات."""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ai.metrics import wer
from ai.transcription import DEFAULT_MODEL, transcribe

model = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MODEL
here = Path(__file__).parent
t0 = time.time(); transcribe(str(next(here.glob("quick_question.wav"))), model); print(f"[{model}] load+warmup {time.time()-t0:.1f}s")
for wav in sorted(here.glob("*.wav")):
    truth = json.loads(wav.with_suffix(".truth.json").read_text(encoding="utf-8"))
    ref = " ".join(t["text"] for t in truth["turns"])
    t0 = time.time(); tr = transcribe(str(wav), model); dt = time.time() - t0
    print(f"{wav.stem:18s} audio={truth['duration']:5.1f}s  took={dt:5.1f}s  (x{dt/truth['duration']:.2f} realtime)  WER={wer(ref, tr.text):.1%}")
