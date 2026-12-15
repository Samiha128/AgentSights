"""
يولّد مكالمات اختبار مونو بأصوات Piper المحلية (رجال/نساء مختلفون) + المرجع الذهبي.
  - overlap_sec: المتحدث يبدأ قبل نهاية السابق (مقاطعة حقيقية)
  - noise: ضجيج خلفية غاوسي نسبي
المخرجات: samples/<name>.wav (16kHz mono) و samples/<name>.truth.json
الاستعمال:  python samples/make_samples.py     (يحتاج مجلد voices/ — انظر README في الأسفل)
"""
import io, json, subprocess, sys, wave
from pathlib import Path

import numpy as np
from piper import PiperVoice

HERE = Path(__file__).parent
VOICES = HERE.parent / "voices"
PAUSE = 0.55
rng = np.random.default_rng(7)  # حتمي: نفس العينات في كل مرة
_cache = {}


def voice(name):
    if name not in _cache:
        _cache[name] = PiperVoice.load(str(VOICES / f"{name}.onnx"))
    return _cache[name]


def say(name, text):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        voice(name).synthesize_wav(text, w)
    buf.seek(0)
    with wave.open(buf) as w:
        sr = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return sr, pcm


for name, cfg in json.loads((HERE / "dialogues.json").read_text(encoding="utf-8")).items():
    sr, turns, t, prev_end = None, [], 0.0, 0.0
    placed = []
    for i, line in enumerate(cfg["lines"]):
        sr, pcm = say(cfg["voices"][line["speaker"]], line["text"])
        dur = len(pcm) / sr
        # المقاطعة تُحسب من نهاية الدور السابق (بلا فترة الصمت)، فيكون التداخل الفعلي = overlap_sec بالضبط.
        start = (max(0.0, prev_end - line["overlap_sec"]) if line.get("overlap_sec") else t) if i else 0.0
        placed.append((start, pcm))
        turns.append({"speaker": line["speaker"], "start": round(start, 2), "end": round(start + dur, 2), "text": line["text"],
                      **({"overlaps_previous": True} if line.get("overlap_sec") else {}),
                      **({"sentiment": line["sentiment"]} if "sentiment" in line else {})})
        prev_end = start + dur
        t = prev_end + PAUSE
    total = int((t + 0.3) * sr)
    mix = np.zeros(total, dtype=np.float32)
    for start, pcm in placed:
        s = int(start * sr); mix[s:s + len(pcm)] += pcm
    if cfg.get("noise"):
        mix += rng.normal(0, cfg["noise"], total).astype(np.float32)
    mix = np.clip(mix * 0.9, -1, 1)
    raw = HERE / f"_{name}.tmp.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-ar", "16000", "-ac", "1", str(HERE / f"{name}.wav")], check=True)
    raw.unlink()
    (HERE / f"{name}.truth.json").write_text(json.dumps({"duration": round(t, 2), "voices": cfg["voices"], "turns": turns}, indent=2), encoding="utf-8")
    print(f"{name}: {len(turns)} turns, {t:.1f}s, voices={cfg['voices']}")
