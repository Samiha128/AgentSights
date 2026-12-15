"""
حدّ فاصل بين "إدارة الطابور" و"الذكاء الاصطناعي". المرحلة 3 تستبدل analyze() فقط.
الطابور لا يعرف شيئًا عن Whisper أو GPT، وهذا ما يجعل تبديل النماذج آمنًا.
"""
import json
import logging
import subprocess
import time

from django.conf import settings

from .services import PermanentError, TransientError


def probe_audio(path: str) -> int:
    """
    الطبقة الرابعة من التحقق: هل يستطيع فك الترميز فعلًا فتح هذا الملف؟
    أغلى من فحص الـ magic bytes، فنؤجله إلى العامل بعد أن يقبل الـ API الطلب.
    """
    cmd = [
        settings.FFPROBE_BIN, "-v", "error",
        "-show_entries", "format=duration:stream=codec_type",
        "-of", "json", path,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired as exc:
        raise TransientError("ffprobe timed out") from exc
    # ffprobe غير موجود = خطأ في النشر وليس خطأ في الملف. نتركه يرتفع كخطأ غير متوقع.

    if proc.returncode != 0:
        raise PermanentError("The file could not be decoded as audio.")
    try:
        info = json.loads(proc.stdout or "{}")
        duration = float(info["format"]["duration"])
        has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    except (KeyError, ValueError, TypeError) as exc:
        raise PermanentError("The file has no readable audio stream.") from exc

    if not has_audio or duration <= 0:
        raise PermanentError("The file contains no audio.")
    if duration > settings.MAX_CALL_DURATION_SEC:
        raise PermanentError(f"Recording too long (max {settings.MAX_CALL_DURATION_SEC // 60} minutes).")
    return int(round(duration))


log = logging.getLogger(__name__)
SCHEMA_VERSION = 1


def _stub(duration_sec: int) -> dict:
    time.sleep(settings.FAKE_ANALYSIS_SECONDS)
    return {"schema_version": SCHEMA_VERSION, "stub": True, "duration_sec": duration_sec}


def _public_error(exc: Exception) -> str:
    """رسالة آمنة تُخزَّن وتُعرض. الاستثناء الكامل يذهب إلى السجل فقط (قد يحوي مسارات أو أسرارًا)."""
    from ai.diarization import DiarizationUnavailable

    return str(exc) if isinstance(exc, DiarizationUnavailable) else "Stage failed unexpectedly."


def analyze(path: str, duration_sec: int) -> dict:
    """
    مراحل معزولة: النسخ إلزامي (إن فشل تفشل المكالمة)، وما بعده اختياري يُسجَّل نجاحه أو فشله.
    مكالمة بنسخ سليم وفصل فاشل خير من مكالمة ضائعة كلها.
    """
    if settings.ANALYSIS_BACKEND == "stub":
        return _stub(duration_sec)

    from ai import behavior, behavior_summary, diarization, sentiment, transcription
    from ai.contract import Turn

    stages: dict[str, dict] = {}

    def timed(name, fn):
        t0 = time.monotonic()
        try:
            out = fn()
            stages[name] = {"status": "ok", "ms": int((time.monotonic() - t0) * 1000)}
            return out
        except Exception as exc:  # مرحلة اختيارية: نعزل فشلها
            log.exception("Stage %s failed", name)
            stages[name] = {"status": "failed", "ms": int((time.monotonic() - t0) * 1000), "error": _public_error(exc)}
            return None

    # 1) النسخ: إلزامي، الاستثناء يصعد ويُفشل المكالمة
    t0 = time.monotonic()
    transcript = transcription.transcribe(path)
    stages["transcription"] = {"status": "ok", "ms": int((time.monotonic() - t0) * 1000), "model": transcript.model}

    # 2) فصل المتحدثين → أدوار
    turns: list[Turn] = []
    segments = None
    if any(seg.words for seg in transcript.segments):
        segments = timed("diarization", lambda: diarization.diarize(path))
        if segments:
            turns = diarization.label_roles(diarization.assign_speakers(transcript, segments))
    else:
        stages["diarization"] = {"status": "skipped", "reason": "no speech detected"}

    # بلا فصل ناجح نعرض النص على الأقل، بأدوار غير معروفة
    display = turns or [Turn("UNKNOWN", "unknown", s.start, s.end, s.text) for s in transcript.segments]

    # 3) التحليل السلوكي: يحتاج دورين معروفين فعلًا (وكيل وزبون)
    behavioral = {"status": "skipped", "reason": "speaker roles unavailable"}
    if {t.role for t in turns} >= {"agent", "customer"}:
        def run_behavior():
            analysis = behavior.analyze_behavior(turns, segments)
            return {"analysis": analysis, "summary": behavior_summary.summarize_behavior(analysis)}

        out = timed("behavioral", run_behavior)
        behavioral = {**stages["behavioral"], **(out or {})}
    stages["behavioral"] = behavioral

    # 4) Sentiment dyal customer: nafs l qa3ida, katkhtaj turns b adwar m3roufa, w ila fchlat ma katw93ch l call.
    sentiment_stage = {"status": "skipped", "reason": "speaker roles unavailable"}
    if any(t.role == "customer" for t in turns):
        out = timed("sentiment", lambda: sentiment.analyze_sentiment(turns))
        sentiment_stage = {**stages["sentiment"], **(out or {})}
    stages["sentiment"] = sentiment_stage

    return {
        "schema_version": SCHEMA_VERSION,
        "transcript": {
            "language": transcript.language,
            "duration": transcript.duration,
            "model": transcript.model,
            "turns": [{"speaker": t.speaker, "role": t.role, "start": t.start, "end": t.end, "text": t.text} for t in display],
        },
        "stages": stages,
    }
