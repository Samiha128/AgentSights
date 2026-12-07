"""python samples/eval_behavior.py — يقارن التحليل السلوكي على مخرجات النماذج بالتحليل على المرجع الذهبي."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
from ai.behavior import analyze_behavior
from ai.contract import Turn
from ai.diarization import assign_speakers, diarize, label_roles
from ai.transcription import transcribe

here = Path(__file__).parent


def row(b):
    w, i, s = b["words_per_minute"], b["interruption_analysis"], b["silence_analysis"]
    return (f"score={b['behavioral_score']:5} agent_wpm={w['agent_wpm']:6} ratio={w['talk_ratio']:4} "
            f"interrupts(a/c)={i['agent_interruptions']}/{i['customer_interruptions']} silence%={s['silence_percentage']:4} "
            f"listen={b['active_listening']['listening_assessment']}")


for wav in sorted(here.glob("*.wav")):
    truth = json.loads(wav.with_suffix(".truth.json").read_text(encoding="utf-8"))
    gold = analyze_behavior([Turn(t["speaker"], t["speaker"], t["start"], t["end"], t["text"]) for t in truth["turns"]])
    segs = diarize(str(wav))
    pred = analyze_behavior(label_roles(assign_speakers(transcribe(str(wav)), segs)), segs)
    print(f"{wav.stem}\n   gold: {row(gold)}\n   pipe: {row(pred)}", flush=True)
