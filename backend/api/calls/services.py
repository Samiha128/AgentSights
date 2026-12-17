"""
انتقالات الحالة. القاعدة: كل انتقال هو UPDATE مشروط بالحالة المتوقعة (compare-and-set).
لماذا؟ لأن عاملين (أو عاملًا ومهمة الصيانة) قد يعملان على السجل نفسه في اللحظة نفسها.
الـ UPDATE المشروط تحسمه قاعدة البيانات: واحد فقط يرى rows=1، والباقون يرون 0 ويتراجعون.

PENDING ──claim──▶ PROCESSING ──▶ COMPLETED
   ▲                  │  └──────▶ FAILED
   └──release/recover─┘
"""
from django.utils import timezone
from django.db.models import F

from .models import Call


class PermanentError(Exception):
    """فشل لن يتغير بإعادة المحاولة (ملف تالف...). نوقف فورًا ولا ندفع مالًا إضافيًا."""


class TransientError(Exception):
    """فشل مؤقت (شبكة، خدمة خارجية مشغولة...). تستحق إعادة المحاولة."""


def claim(call_id: int):
    """pending → processing. يعيد السجل إن فزنا بالاستحواذ، و None إن سبقنا غيرنا."""
    now = timezone.now()
    won = Call.objects.filter(pk=call_id, status=Call.Status.PENDING).update(
        status=Call.Status.PROCESSING,
        started_at=now,
        attempts=F("attempts") + 1,
        progress={},
        updated_at=now,
    )
    return Call.objects.get(pk=call_id) if won else None


def save_progress(call_id: int, snapshot: dict) -> None:
    """Only while processing, and without touching updated_at semantics beyond 'alive' (the stuck-call sweeper uses started_at)."""
    Call.objects.filter(pk=call_id, status=Call.Status.PROCESSING).update(progress=snapshot)


def complete(call_id: int, duration_sec: int, results: dict) -> bool:
    now = timezone.now()
    return bool(
        Call.objects.filter(pk=call_id, status=Call.Status.PROCESSING).update(
            status=Call.Status.COMPLETED,
            duration_sec=duration_sec,
            results=results,
            progress={},
            error_message="",
            finished_at=now,
            updated_at=now,
        )
    )


def fail(call_id: int, message: str) -> bool:
    now = timezone.now()
    return bool(
        Call.objects.filter(pk=call_id, status__in=[Call.Status.PENDING, Call.Status.PROCESSING]).update(
            status=Call.Status.FAILED,
            error_message=message[:1000],
            finished_at=now,
            updated_at=now,
        )
    )


def release(call_id: int) -> bool:
    """processing → pending (لإعادة المحاولة). لا يصفّر attempts: السقف يبقى فعّالًا."""
    return bool(
        Call.objects.filter(pk=call_id, status=Call.Status.PROCESSING).update(
            status=Call.Status.PENDING, progress={}, updated_at=timezone.now()
        )
    )
