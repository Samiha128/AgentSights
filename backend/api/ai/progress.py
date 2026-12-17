"""
Live progress of one call analysis: which step is running, how long each step took, and a percentage where
the step can know it (transcription). Pure Python (no Django): the caller decides where snapshots are saved.
"""
import time
from datetime import datetime, timezone
from typing import Callable

STEPS = ("transcription", "diarization", "behavioral", "sentiment", "llm", "scoring")
MIN_SAVE_INTERVAL = 2.0  # seconds: do not hit the database on every transcribed segment


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProgressTracker:
    def __init__(self, save: Callable[[dict], None] | None = None, clock: Callable[[], float] = time.monotonic):
        self._save = save
        self._clock = clock
        self._last_save = float("-inf")
        self.steps = {name: {"name": name, "status": "pending"} for name in STEPS}
        self.current: str | None = None
        self.phase: str | None = None  # e.g. "loading_model" / "transcribing" inside a step
        self.stage_started_at: str | None = None
        self.started_at = _now_iso()

    def snapshot(self) -> dict:
        return {
            "current": self.current,
            "phase": self.phase,
            "stage_started_at": self.stage_started_at,
            "started_at": self.started_at,
            "steps": [dict(s) for s in self.steps.values()],
        }

    def _flush(self, force: bool = False):
        now = self._clock()
        if self._save and (force or now - self._last_save >= MIN_SAVE_INTERVAL):
            self._last_save = now
            try:
                self._save(self.snapshot())
            except Exception:  # progress is a nicety: it must never break the analysis
                pass

    def start(self, name: str, phase: str | None = None):
        self.current, self.phase, self.stage_started_at = name, phase, _now_iso()
        self.steps[name] = {"name": name, "status": "running"}
        self._flush(force=True)

    def update(self, phase: str | None = None, pct: float | None = None):
        if self.current is None:
            return
        if phase is not None:
            self.phase = phase
        if pct is not None:
            self.steps[self.current]["pct"] = max(0, min(99, int(pct)))
        self._flush(force=phase is not None)

    def finish(self, name: str, status: str, ms: int | None = None, reason: str | None = None):
        step = {"name": name, "status": status}
        if ms is not None:
            step["ms"] = ms
        if reason:
            step["reason"] = reason
        self.steps[name] = step
        if self.current == name:
            self.current, self.phase = None, None
        self._flush(force=True)

    def skip(self, name: str, reason: str):
        self.finish(name, "skipped", reason=reason)
