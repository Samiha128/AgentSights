"""
التحليل السلوكي: كيف تكلّم الوكيل، لا ماذا قال. قواعد صرفة بلا نماذج، فالنتيجة حتمية وتُختبر بدقة.

صيغة المخرجات مطابقة للمشروع المرجعي (نفس المفاتيح والعتبات) كي تعمل معها أي واجهة مبنية عليه.
انحرافان مقصودان عن الأصل (لهما اختبارات):
  1) السؤال وعبارات الإصغاء تُطابَق بحدود الكلمات: "Cancel my account" لم تعد سؤالًا ("can..."), و"bright" ليست "right".
  2) المقاطعات تُكشف أيضًا من تداخل مقاطع فصل المتحدثين، لأن أزمنة كلمات Whisper لا تتداخل أبدًا (انظر _interruptions_from_segments).
"""
import re

from . import phrases
from .contract import SpeakerSegment, Turn

# ── العتبات (قرارات عمل: تُنقل لاحقًا إلى الإعدادات) ──
MIN_SILENCE_GAP = 0.5  # فجوة أقصر من هذا ليست "صمتًا"
INTERRUPTION_OVERLAP = 0.3  # تداخل أطول من هذا (ثانية) بين أدوار النص = مقاطعة
# تداخل مقاطع pyannote يُقاس أقصر من الحقيقة (حدود المقاطع تتقلص): على عينتينا 0.41 و0.29 بدل 0.7 و0.7.
# 0.25 معايَرة على عينتين اصطناعيتين فقط → أعد التحقق منها على مكالمات حقيقية قبل الاعتماد عليها.
DIARIZATION_OVERLAP = 0.25
DEDUP_WINDOW = 1.0  # مقاطعتان في هذا النطاق الزمني تُعدّان حدثًا واحدًا

_ROLE_LABEL = {"agent": "Agent", "customer": "Customer"}


def _word_pattern(items: list[str]) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(re.escape(p) for p in sorted(items, key=len, reverse=True)) + r")\b", re.I)


_LISTENING_RE = _word_pattern(phrases.LISTENING_PHRASES)
_QUESTION_WORDS = set(phrases.QUESTION_WORDS)


def _to_dicts(turns: list[Turn]) -> list[dict]:
    return [
        {"speaker": _ROLE_LABEL.get(t.role, "Unknown"), "text": t.text, "start_time": t.start, "end_time": t.end}
        for t in turns
    ]


# ── المقاييس ──────────────────────────────────────────────────────────────────

def _pacing(wpm: float) -> str:
    if wpm == 0:
        return "unknown"
    if wpm < 120:
        return "too_slow"
    if wpm <= 180:
        return "optimal"
    if wpm <= 220:
        return "slightly_fast"
    return "too_fast"


def _wpm(turns: list[dict]) -> tuple[float, int, float]:
    if not turns:
        return 0.0, 0, 0.0
    words = sum(len(t["text"].split()) for t in turns)
    duration = sum(t["end_time"] - t["start_time"] for t in turns)
    if duration == 0:
        return 0.0, words, 0.0
    return round(words / duration * 60, 1), words, round(duration, 2)


def _words_per_minute(agent: list[dict], customer: list[dict]) -> dict:
    a_wpm, a_words, a_dur = _wpm(agent)
    c_wpm, c_words, c_dur = _wpm(customer)
    return {
        "agent_wpm": a_wpm, "agent_total_words": a_words, "agent_talk_time_sec": a_dur, "agent_pacing": _pacing(a_wpm),
        "customer_wpm": c_wpm, "customer_total_words": c_words, "customer_talk_time_sec": c_dur, "customer_pacing": _pacing(c_wpm),
        "talk_ratio": round(a_words / max(c_words, 1), 2),
    }


def _silences(turns: list[dict]) -> dict:
    if len(turns) < 2:
        return {"silence_count": 0, "total_silence_sec": 0.0, "silence_percentage": 0.0,
                "avg_silence_duration": 0.0, "longest_silence": 0.0, "silences": []}
    ordered = sorted(turns, key=lambda t: t["start_time"])
    found = []
    for cur, nxt in zip(ordered, ordered[1:]):
        gap = nxt["start_time"] - cur["end_time"]
        if gap >= MIN_SILENCE_GAP:
            found.append({"start": cur["end_time"], "end": nxt["start_time"], "duration": round(gap, 2),
                          "after_speaker": cur["speaker"], "before_speaker": nxt["speaker"]})
    total = sum(s["duration"] for s in found)
    call_len = max(t["end_time"] for t in turns) or 1
    return {
        "silence_count": len(found),
        "total_silence_sec": round(total, 2),
        "silence_percentage": round(total / call_len * 100, 1),
        "avg_silence_duration": round(total / len(found), 2) if found else 0.0,
        "longest_silence": round(max((s["duration"] for s in found), default=0.0), 2),
        "silences": found[:10],
    }


def _interruptions_from_turns(turns: list[dict]) -> list[dict]:
    ordered = sorted(turns, key=lambda t: t["start_time"])
    found = []
    for cur, nxt in zip(ordered, ordered[1:]):
        overlap = cur["end_time"] - nxt["start_time"]
        if overlap > INTERRUPTION_OVERLAP and cur["speaker"] != nxt["speaker"]:
            found.append({"timestamp": nxt["start_time"], "interrupted_speaker": cur["speaker"],
                          "interrupting_speaker": nxt["speaker"], "overlap_duration": round(overlap, 2),
                          "interrupted_text": cur["text"][:100]})
    return found


def _interruptions_from_segments(segments: list[SpeakerSegment], role_of: dict[str, str], rows: list[dict]) -> list[dict]:
    """
    Whisper ينسخ المونو كتيار كلمات واحد متتابع، فأدواره لا تتداخل زمنيًا مهما تداخل الصوت (قِسنا ذلك: 0 من 2).
    مقاطع pyannote هي التي تتداخل فعلًا. المقاطِع هو من يبدأ بعد، والآخر ما زال يتكلم.
    حدث واحد لكل مقطع مقاطِع (نختار الأكبر تداخلًا).
    """
    segs = sorted(segments, key=lambda s: s.start)
    found = []
    for i, nxt in enumerate(segs):
        best = None
        for prev in segs[:i]:
            if role_of.get(prev.speaker, "?") == role_of.get(nxt.speaker, "?") or prev.speaker == nxt.speaker:
                continue
            overlap = min(prev.end, nxt.end) - nxt.start
            if nxt.start > prev.start and overlap > DIARIZATION_OVERLAP and (best is None or overlap > best[1]):
                best = (prev, overlap)
        if best:
            prev, overlap = best
            interrupted = role_of.get(prev.speaker, "Unknown")
            text = next((r["text"] for r in rows if r["speaker"] == interrupted and r["start_time"] <= nxt.start <= r["end_time"] + 0.5), "")
            found.append({"timestamp": round(nxt.start, 2), "interrupted_speaker": interrupted,
                          "interrupting_speaker": role_of.get(nxt.speaker, "Unknown"), "overlap_duration": round(overlap, 2),
                          "interrupted_text": text[:100]})
    return found


def _interruptions(turns: list[dict], segments: list[SpeakerSegment] | None = None, role_of: dict[str, str] | None = None) -> dict:
    if len(turns) < 2:
        return {"interruption_count": 0, "agent_interruptions": 0, "customer_interruptions": 0, "interruptions": []}
    found = _interruptions_from_turns(turns)
    if segments and role_of:
        for item in _interruptions_from_segments(segments, role_of, turns):
            if all(abs(item["timestamp"] - f["timestamp"]) > DEDUP_WINDOW for f in found):
                found.append(item)
    found.sort(key=lambda f: f["timestamp"])
    return {
        "interruption_count": len(found),
        "agent_interruptions": sum(1 for i in found if i["interrupting_speaker"].lower() == "agent"),
        "customer_interruptions": sum(1 for i in found if i["interrupting_speaker"].lower() == "customer"),
        "interruptions": found,
    }


def _assess_response(avg: float) -> str:
    if avg == 0:
        return "unknown"
    if avg < 0.5:
        return "too_quick"
    if avg <= 2.0:
        return "optimal"
    if avg <= 4.0:
        return "acceptable"
    return "too_slow"


def _response_times(turns: list[dict]) -> dict:
    if len(turns) < 2:
        return {"avg_agent_response_time": 0.0, "avg_customer_response_time": 0.0, "response_times": []}
    ordered = sorted(turns, key=lambda t: t["start_time"])
    agent_rt, customer_rt, details = [], [], []
    for cur, nxt in zip(ordered, ordered[1:]):
        if cur["speaker"] == nxt["speaker"]:
            continue
        rt = nxt["start_time"] - cur["end_time"]
        if rt >= 0:
            details.append({"timestamp": nxt["start_time"], "responding_speaker": nxt["speaker"], "response_time": round(rt, 2)})
            (agent_rt if nxt["speaker"].lower() == "agent" else customer_rt).append(rt)
    avg_a = sum(agent_rt) / len(agent_rt) if agent_rt else 0
    return {
        "avg_agent_response_time": round(avg_a, 2),
        "avg_customer_response_time": round(sum(customer_rt) / len(customer_rt), 2) if customer_rt else 0.0,
        "agent_response_assessment": _assess_response(avg_a),
        "response_times": details[:10],
    }


def _is_question(text: str) -> bool:
    if "?" in text:
        return True
    first = re.match(r"[a-z']+", text.strip().lower())
    return bool(first) and first.group() in _QUESTION_WORDS


def _questions(agent: list[dict], customer: list[dict]) -> dict:
    a = sum(_is_question(t["text"]) for t in agent)
    c = sum(_is_question(t["text"]) for t in customer)
    rate = a / len(agent) if agent else 0
    return {"agent_questions": a, "customer_questions": c, "agent_question_rate": round(rate, 2),
            "question_pattern": "good" if 0.2 <= rate <= 0.6 else "needs_improvement"}


def _active_listening(agent: list[dict]) -> dict:
    hits = [{"timestamp": t["start_time"], "text": t["text"][:100]} for t in agent if _LISTENING_RE.search(t["text"])]
    rate = len(hits) / len(agent) if agent else 0
    return {"acknowledgment_count": len(hits), "acknowledgment_rate": round(rate, 2),
            "listening_assessment": "excellent" if rate >= 0.4 else "good" if rate >= 0.2 else "needs_improvement",
            "acknowledgment_examples": hits[:5]}


def _score(w: dict, sil: dict, intr: dict, resp: dict, q: dict, listen: dict) -> float:
    score = 100.0
    score -= {"too_fast": 15, "too_slow": 10, "slightly_fast": 5}.get(w["agent_pacing"], 0)
    score -= min(intr["agent_interruptions"] * 5, 20)
    score -= {"too_slow": 15, "too_quick": 10}.get(resp.get("agent_response_assessment", "unknown"), 0)
    if q["question_pattern"] == "needs_improvement":
        score -= 10
    score -= {"needs_improvement": 20, "good": 10}.get(listen["listening_assessment"], 0)
    if sil["silence_percentage"] > 30:
        score -= 10
    elif sil["silence_percentage"] > 20:
        score -= 5
    if w["talk_ratio"] > 3.0:
        score -= 10
    elif w["talk_ratio"] > 2.0:
        score -= 5
    total = w["agent_total_words"] + w["customer_total_words"]
    # حارس: الوكيل يتكلم عادةً ≥ 40% من الكلمات. أقل من ذلك غالبًا يعني أن الأدوار انعكست.
    if total > 50 and w["agent_total_words"] / total < 0.40:
        score -= 15
    return max(round(score, 1), 0.0)


def assess(score: float) -> str:
    if score >= 90:
        return "excellent"
    if score >= 75:
        return "good"
    if score >= 60:
        return "acceptable"
    if score >= 40:
        return "needs_improvement"
    return "poor"


def analyze_behavior(turns: list[Turn], segments: list[SpeakerSegment] | None = None) -> dict:
    """segments: مقاطع فصل المتحدثين (اختيارية). بدونها لا نكشف إلا المقاطعات الظاهرة في أزمنة أدوار النص."""
    if not turns:
        return {"words_per_minute": {}, "silence_analysis": {}, "interruption_analysis": {}, "response_time_analysis": {},
                "question_analysis": {}, "active_listening": {}, "behavioral_score": 0.0, "overall_assessment": "unknown"}
    rows = _to_dicts(turns)
    agent = [t for t in rows if t["speaker"] == "Agent"]
    customer = [t for t in rows if t["speaker"] == "Customer"]
    w, sil = _words_per_minute(agent, customer), _silences(rows)
    role_of = {t.speaker: _ROLE_LABEL.get(t.role, "Unknown") for t in turns}  # تسمية pyannote → دور
    intr, resp = _interruptions(rows, segments, role_of), _response_times(rows)
    q, listen = _questions(agent, customer), _active_listening(agent)
    score = _score(w, sil, intr, resp, q, listen)
    return {"words_per_minute": w, "silence_analysis": sil, "interruption_analysis": intr, "response_time_analysis": resp,
            "question_analysis": q, "active_listening": listen, "behavioral_score": score, "overall_assessment": assess(score)}
