"""python samples/eval_diarization.py — يقيس فصل المتحدثين وتحديد الأدوار بالمرجع الذهبي."""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # التوكن يُقرأ من البيئة ولا يُطبع أبدًا

from ai.diarization import assign_speakers, diarize, label_roles
from ai.metrics import role_accuracy
from ai.transcription import transcribe

here = Path(__file__).parent
for wav in sorted(here.glob("*.wav")):
    truth = json.loads(wav.with_suffix(".truth.json").read_text(encoding="utf-8"))
    tr = transcribe(str(wav))
    t0 = time.time(); segs = diarize(str(wav)); dt = time.time() - t0
    turns = label_roles(assign_speakers(tr, segs))
    r = role_accuracy(truth["turns"], turns)
    print(f"{wav.stem:17s} diarize={dt:5.1f}s  speakers_found={len({s.speaker for s in segs})}  "
          f"turns={len(turns)}/{len(truth['turns'])}  accuracy={r['accuracy']:.1%}  "
          f"attribution={r['attribution_accuracy']:.1%}  wrong={r['misattributed_frames']}  uncovered={r['uncovered_frames']}  "
          f"overlap_skipped={r['overlap_frames_skipped']}", flush=True)
