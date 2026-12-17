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
    from ai.llm_analysis import AnalysisError
    from ai.llm_client import LLMError

    # These messages are written to never contain secrets or transcript text, so they are safe to show.
    safe = (DiarizationUnavailable, AnalysisError, LLMError)
    return str(exc) if isinstance(exc, safe) else "Stage failed unexpectedly."


def analyze(path: str, duration_sec: int, progress=None) -> dict:
    """
    مراحل معزولة: النسخ إلزامي (إن فشل تفشل المكالمة)، وما بعده اختياري يُسجَّل نجاحه أو فشله.
    مكالمة بنسخ سليم وفصل فاشل خير من مكالمة ضائعة كلها.
    """
    if settings.ANALYSIS_BACKEND == "stub":
        return _stub(duration_sec)

    from ai import behavior, behavior_summary, diarization, llm_analysis, scoring, sentiment, transcription
    from ai.contract import Turn
    from ai.progress import ProgressTracker

    progress = progress or ProgressTracker()  # no tracker given (tests, scripts): a silent one
    stages: dict[str, dict] = {}

    def timed(name, fn):
        progress.start(name)
        t0 = time.monotonic()
        try:
            out = fn()
            ms = int((time.monotonic() - t0) * 1000)
            stages[name] = {"status": "ok", "ms": ms}
            progress.finish(name, "ok", ms)
            return out
        except Exception as exc:  # مرحلة اختيارية: نعزل فشلها
            log.exception("Stage %s failed", name)
            ms = int((time.monotonic() - t0) * 1000)
            stages[name] = {"status": "failed", "ms": ms, "error": _public_error(exc)}
            progress.finish(name, "failed", ms)
            return None

    # 1) النسخ: إلزامي، الاستثناء يصعد ويُفشل المكالمة
    progress.start("transcription", "loading_model")
    t0 = time.monotonic()
    transcript = transcription.transcribe(path, on_progress=lambda phase, pct=None: progress.update(phase, pct))
    ms = int((time.monotonic() - t0) * 1000)
    stages["transcription"] = {"status": "ok", "ms": ms, "model": transcript.model}
    progress.finish("transcription", "ok", ms)

    # 2) فصل المتحدثين → أدوار
    turns: list[Turn] = []
    segments = None
    if any(seg.words for seg in transcript.segments):
        segments = timed("diarization", lambda: diarization.diarize(path))
        if segments:
            turns = diarization.label_roles(diarization.assign_speakers(transcript, segments))
    else:
        stages["diarization"] = {"status": "skipped", "reason": "no speech detected"}
        progress.skip("diarization", "no speech detected")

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
    if behavioral.get("status") == "skipped":
        progress.skip("behavioral", behavioral["reason"])

    # 4) Sentiment dyal customer: nafs l qa3ida, katkhtaj turns b adwar m3roufa, w ila fchlat ma katw93ch l call.
    sentiment_stage = {"status": "skipped", "reason": "speaker roles unavailable"}
    if any(t.role == "customer" for t in turns):
        out = timed("sentiment", lambda: sentiment.analyze_sentiment(turns))
        sentiment_stage = {**stages["sentiment"], **(out or {})}
    stages["sentiment"] = sentiment_stage
    if sentiment_stage.get("status") == "skipped":
        progress.skip("sentiment", sentiment_stage["reason"])

    # 5) LLM analysis (summary, intent, resolution, rubric with evidence, coaching). Optional like the others:
    # no key = skipped, provider down = failed, and the call keeps everything computed above.
    llm_stage = {"status": "skipped", "reason": "speaker roles unavailable"}
    if {t.role for t in turns} >= {"agent", "customer"}:
        if llm_analysis.is_configured():
            out = timed("llm", lambda: llm_analysis.analyze_cached(turns))
            llm_stage = {**stages["llm"], **(out or {})}
        else:
            llm_stage = {"status": "skipped", "reason": "LLM_API_KEY is not set"}
    stages["llm"] = llm_stage
    if llm_stage.get("status") == "skipped":
        progress.skip("llm", llm_stage["reason"])

    # 6) Dashboard numbers (quality score, skills, estimated CSAT): pure formulas over the stages above, no AI.
    # Works with whatever is available (e.g. no LLM -> quality = behavioural score only) and says what it used.
    if stages["behavioral"].get("status") == "ok" or stages["sentiment"].get("status") == "ok":
        out = timed("scoring", lambda: scoring.score_call(stages))
        stages["scoring"] = {**stages["scoring"], **(out or {})}
    else:
        stages["scoring"] = {"status": "skipped", "reason": "no behavioral or sentiment result"}
        progress.skip("scoring", "no behavioral or sentiment result")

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
