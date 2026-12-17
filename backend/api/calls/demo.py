"""
Demo mode (DEMO_MODE=1): a public showcase that cannot run Whisper/pyannote (they need ~8 GB of RAM).
Instead of analysing an upload, we recognise the sample recordings by the SHA-256 of their bytes and serve the analysis
that the REAL pipeline produced earlier (demo/demo_calls.json, made by `manage.py export_demo`).
Nothing is faked: the numbers are real pipeline output, only computed ahead of time. Any other file is refused.
"""
import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .models import Call

FIXTURE = Path(settings.BASE_DIR) / "demo" / "demo_calls.json"


@lru_cache(maxsize=1)
def load_fixture() -> dict[str, dict]:
    """content_hash -> {filename, duration_sec, results}."""
    try:
        entries = json.loads(FIXTURE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        entries = []
    return {e["content_hash"]: e for e in entries}


def create_demo_call(agent, entry: dict, filename: str | None = None, file_size: int = 0, when=None) -> Call:
    """A COMPLETED call carrying precomputed results. No audio is stored (nothing to analyse, nothing to leak)."""
    now = when or timezone.now()
    call = Call.objects.create(
        agent=agent, audio_file="", original_filename=(filename or entry["filename"])[:255], file_size=file_size,
        content_hash=entry["content_hash"], status=Call.Status.COMPLETED, duration_sec=entry["duration_sec"],
        results=entry["results"], attempts=1, started_at=now, finished_at=now,
    )
    if when:  # created_at is auto_now_add: backdate with an UPDATE so dashboards show a history
        Call.objects.filter(pk=call.pk).update(created_at=when)
        call.refresh_from_db()
    return call
