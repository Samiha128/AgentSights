"""النسخ الصوتي المحلي (faster-whisper على CPU)."""
import os
import time
from functools import lru_cache

from .contract import Segment, Transcript, Word

DEFAULT_MODEL = os.getenv("WHISPER_MODEL", "small.en")  # إنجليزية فقط: أدق وأسرع من النموذج متعدد اللغات


@lru_cache(maxsize=1)
def _load(model_name: str):
    """
    تحميل النموذج مكلف (ثوانٍ وجيجابايتات). نحمّله مرة واحدة لكل عملية عامل ونعيد استعماله،
    بدل تحميله مع كل مكالمة.
    """
    from faster_whisper import WhisperModel  # استيراد متأخر: لا نحمّل المكتبة الثقيلة إلا عند الحاجة

    return WhisperModel(
        model_name,
        device="cpu",
        compute_type="int8",  # أخف ذاكرة وأسرع على CPU بخسارة دقة طفيفة
        download_root=os.getenv("WHISPER_MODEL_DIR") or None,
        cpu_threads=int(os.getenv("WHISPER_CPU_THREADS", "0")),  # 0 = تلقائي
    )


def transcribe(audio_path: str, model_name: str = DEFAULT_MODEL, on_progress=None) -> Transcript:
    """`on_progress(phase, pct)` is optional: phase "loading_model" then "transcribing" (pct 0-100 of the audio done)."""
    report = on_progress or (lambda phase, pct=None: None)
    report("loading_model", None)  # first run downloads the model: this can take minutes
    model = _load(model_name)
    report("transcribing", 0)
    segments_iter, info = model.transcribe(
        audio_path,
        language="en",
        word_timestamps=True,  # نحتاجها لفصل المتحدثين ولحساب المقاطعات والصمت
        vad_filter=True,  # يتجاهل الصمت: يقلل الهلوسة (نص مخترع فوق الصمت)
        beam_size=5,
    )
    segments = []
    for s in segments_iter:  # المولّد يعمل هنا فعليًا: التفريغ كسول
        segments.append(Segment(
            start=round(s.start, 2),
            end=round(s.end, 2),
            text=s.text.strip(),
            words=[Word(round(w.start, 2), round(w.end, 2), w.word.strip(), round(w.probability, 3)) for w in (s.words or [])],
        ))
        if info.duration:
            report("transcribing", 100 * s.end / info.duration)
    return Transcript(language=info.language, duration=round(info.duration, 2), model=f"faster-whisper:{model_name}", segments=segments)
