"""
Smoke test dyal Celery HA9I9I: broker (Redis) + worker (process mn3zl) + DB, bla mocks.

Tests l-3adiyin kay-t-sta3mlo `.apply()` (l-task kat-t-nfdh f nafs l-process), w hadchi ma kay-ktchf-ch:
  - Redis ma m7loulch / settings dyal broker ghalat
  - l-worker ma kay-3rfch l-task (autodiscover)
  - serialization dyal args
Hna kan-b3to call l broker b3d ma nn-chghlo worker, w kan-tsnno l-DB t-wlli `completed`.

Shghl (worker khass ykoun khddam b ANALYSIS_BACKEND=stub):  python scripts/celery_smoke.py
"""
import io
import os
import sys
import time
import uuid
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api.settings")

import django  # noqa: E402

django.setup()

from django.core.files.base import ContentFile  # noqa: E402

from calls.models import Call  # noqa: E402
from calls.tasks import enqueue_analysis  # noqa: E402
from users.models import MyUser  # noqa: E402

TIMEOUT_SEC = int(os.getenv("SMOKE_TIMEOUT_SEC", "60"))


def tiny_wav() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * 8000)
    return buf.getvalue()


def main() -> int:
    agent, _ = MyUser.objects.get_or_create(username="smoke-agent")
    call = Call(agent=agent, original_filename="smoke.wav", file_size=1, content_hash=uuid.uuid4().hex + uuid.uuid4().hex)
    call.audio_file.save("smoke.wav", ContentFile(tiny_wav()), save=False)
    call.save()
    try:
        if not enqueue_analysis(call.id):
            print("FAIL: could not enqueue (is the broker reachable? check CELERY_BROKER_URL)")
            return 1
        deadline = time.monotonic() + TIMEOUT_SEC
        while time.monotonic() < deadline:
            call.refresh_from_db()
            if call.status in (Call.Status.COMPLETED, Call.Status.FAILED):
                break
            time.sleep(0.5)
        print(f"status={call.status} results={call.results} error={call.error_message!r}")
        if call.status != Call.Status.COMPLETED:
            print(f"FAIL: call did not complete within {TIMEOUT_SEC}s (is a worker running?)")
            return 1
        print("OK: the worker picked the task from the broker and wrote the result to the DB")
        return 0
    finally:
        call.audio_file.delete(save=False)
        call.delete()
        agent.delete()


if __name__ == "__main__":
    sys.exit(main())
