"""
فصل المتحدثين على تسجيل مونو.

الطبقات:
  1) diarize()          -> نموذج pyannote: "من تكلم ومتى" (يحتاج HF_TOKEN وترخيصًا مقبولًا)
  2) assign_speakers()  -> يربط كلمات Whisper بالمتحدثين ويجمعها في أدوار. منطق صرف: يُختبر بلا نماذج.
  3) label_roles()      -> أي المتحدثين وكيل وأيهم زبون
فصل الطبقات يعني أننا نستطيع تبديل (1) بنموذج آخر دون تغيير (2) و(3)، وكل منهما يُختبر منفردًا.
"""
import os
from collections import defaultdict
from functools import lru_cache

from . import phrases
from .contract import SpeakerSegment, Transcript, Turn

PIPELINE_ID = "pyannote/speaker-diarization-3.1"


class DiarizationUnavailable(RuntimeError):
    """النموذج لا يمكن تشغيله (لا توكن/لا ترخيص). خطأ إعداد وليس خطأ في الملف."""


@lru_cache(maxsize=1)
def _pipeline():
    token = os.getenv("HF_TOKEN")
    if not token:
        raise DiarizationUnavailable(
            "HF_TOKEN is not set. Create a HuggingFace token and accept the terms of "
            f"{PIPELINE_ID} and pyannote/segmentation-3.0."
        )
    import torch
    from pyannote.audio import Pipeline

    pipe = Pipeline.from_pretrained(PIPELINE_ID, use_auth_token=token)
    if pipe is None:
        raise DiarizationUnavailable("Could not load the pipeline: the model terms were probably not accepted for this token.")
    pipe.to(torch.device("cpu"))
    return pipe


def diarize(audio_path: str, num_speakers: int = 2) -> list[SpeakerSegment]:
    """مكالمة مركز اتصال = متحدثان بالتعريف: تثبيت العدد يرفع الدقة كثيرًا."""
    result = _pipeline()(audio_path, num_speakers=num_speakers)
    return [SpeakerSegment(round(seg.start, 2), round(seg.end, 2), spk) for seg, _, spk in result.itertracks(yield_label=True)]


# ── 2) ربط الكلمات بالمتحدثين ───────────────────────────────────────────────

def _speaker_for_span(start: float, end: float, segments: list[SpeakerSegment]) -> str | None:
    """المتحدث صاحب أكبر تداخل زمني مع الكلمة. إن لم يوجد تداخل فأقرب مقطع (كلمة على حافة الصمت)."""
    best, best_overlap = None, 0.0
    for s in segments:
        overlap = min(end, s.end) - max(start, s.start)
        if overlap > best_overlap:
            best, best_overlap = s.speaker, overlap
    if best is not None:
        return best
    mid = (start + end) / 2
    nearest = min(segments, key=lambda s: 0 if s.start <= mid <= s.end else min(abs(mid - s.start), abs(mid - s.end)), default=None)
    return nearest.speaker if nearest else None


def assign_speakers(transcript: Transcript, segments: list[SpeakerSegment], max_gap: float = 2.0) -> list[Turn]:
    """
    كل كلمة تأخذ متحدثها، ثم تُجمع الكلمات المتتالية لنفس المتحدث في دور واحد.
    max_gap: صمت أطول من هذا يقطع الدور حتى لو بقي المتحدث نفسه (يفصل "سؤالين" متباعدين).
    """
    words = [w for seg in transcript.segments for w in seg.words]
    if not words or not segments:
        return []
    turns: list[Turn] = []
    for w in words:
        spk = _speaker_for_span(w.start, w.end, segments) or "UNKNOWN"
        cur = turns[-1] if turns else None
        if cur and cur.speaker == spk and w.start - cur.end <= max_gap:
            cur.text += " " + w.text
            cur.end = w.end
        else:
            turns.append(Turn(speaker=spk, role="unknown", start=w.start, end=w.end, text=w.text))
    return turns


# ── 3) تحديد الوكيل ──────────────────────────────────────────────────────────

def _score(text: str, phrase_list: list[str]) -> int:
    t = text.lower()
    return sum(t.count(p) for p in phrase_list)


def label_roles(turns: list[Turn]) -> list[Turn]:
    """
    أي المتحدثين وكيل؟ نجمع نقاط العبارات المميزة لكل متحدث (وكيل − زبون)، والأعلى هو الوكيل.
    عند التعادل: من تكلم أولًا (في المكالمات الواردة يفتح الوكيل المكالمة).
    هذا حدس وليس نموذجًا: نقيس دقته بالمرجع الذهبي ولا نفترضه.
    """
    speakers = list(dict.fromkeys(t.speaker for t in turns))  # بالترتيب الزمني لأول ظهور
    if len(speakers) != 2:
        return turns  # متحدث واحد أو أكثر من اثنين: لا نخمّن
    text_of = defaultdict(str)
    for t in turns:
        text_of[t.speaker] += " " + t.text
    agent_score = {s: _score(text_of[s], phrases.AGENT_PHRASES) - _score(text_of[s], phrases.CUSTOMER_PHRASES) for s in speakers}
    agent = max(speakers, key=lambda s: (agent_score[s], -speakers.index(s)))
    for t in turns:
        t.role = "agent" if t.speaker == agent else "customer"
    return turns
