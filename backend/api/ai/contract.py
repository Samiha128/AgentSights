"""
عقد البيانات بين وحدات الذكاء الاصطناعي. لا يوجد هنا Django ولا Celery:
كل وحدة تأخذ هذه الأنواع وتُعيدها، فنختبرها منفردة ونبدّل نموذجها بلا لمس الطابور.
"""
from dataclasses import asdict, dataclass, field


@dataclass
class Word:
    start: float
    end: float
    text: str
    prob: float = 1.0


@dataclass
class Segment:
    start: float
    end: float
    text: str
    words: list[Word] = field(default_factory=list)


@dataclass
class Transcript:
    language: str
    duration: float
    model: str  # أي نموذج أنتج هذا النص: ضروري عند مقارنة النتائج بعد تغيير النموذج
    segments: list[Segment]

    @property
    def text(self) -> str:
        return " ".join(s.text.strip() for s in self.segments)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SpeakerSegment:
    """مخرج نموذج فصل المتحدثين: من تكلم ومتى (الأسماء اعتباطية: SPEAKER_00...)."""
    start: float
    end: float
    speaker: str


@dataclass
class Turn:
    speaker: str  # تسمية النموذج الاعتباطية
    role: str  # "agent" | "customer" | "unknown" — القيمة التي يفهمها باقي النظام
    start: float
    end: float
    text: str
