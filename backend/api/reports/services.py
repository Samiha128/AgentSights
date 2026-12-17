"""
Report generation: loads the calls of a period, hands plain dicts to the pure functions in `ai/` and stores the result.
Only this file talks to the database; the maths stays in ai/reporting.py and ai/scoring.py (unit-tested without Django).
"""
from datetime import date, timedelta

from django.db.models import Q

from ai import report_summary, reporting, scoring
from ai.llm_client import LLMClient
from calls.models import Call
from users.models import MyUser

from .models import Report

MAX_DAYS = 366
DEFAULT_DAYS = {Report.Type.WEEKLY: 7, Report.Type.MONTHLY: 30}


class ReportError(ValueError):
    """Bad request (dates, type). The message is safe to show to the client."""


def resolve_period(report_type: str, start: date | None, end: date | None, today: date | None = None) -> tuple[date, date]:
    today = today or date.today()
    end = end or today
    start = start or end - timedelta(days=DEFAULT_DAYS[report_type] - 1)
    if start > end:
        raise ReportError("start_date must not be after end_date.")
    if (end - start).days >= MAX_DAYS:
        raise ReportError(f"A report cannot cover more than {MAX_DAYS} days.")
    return start, end


def _calls(agent, start: date, end: date):
    return (Call.objects.filter(agent=agent, status=Call.Status.COMPLETED, results__isnull=False)
            .filter(Q(created_at__date__gte=start) & Q(created_at__date__lte=end)).order_by("created_at"))


def _scores_of(call: Call) -> dict:
    """Use the numbers stored by the pipeline; recompute only for calls analysed before the scoring stage existed."""
    stages = (call.results or {}).get("stages") or {}
    stored = stages.get("scoring") or {}
    return stored if stored.get("status") == "ok" and "quality" in stored else scoring.score_call(stages)


def _records(agent, start, end) -> list[dict]:
    return [reporting.call_record((c.results or {}).get("stages") or {}, _scores_of(c), c.created_at.date().isoformat(), c.duration_sec or 0, call_id=c.id)
            for c in _calls(agent, start, end)]


def _mean_score(agent, start, end) -> float | None:
    values = [r["score"] for r in _records(agent, start, end) if r["score"] is not None]
    return sum(values) / len(values) if values else None


def _cohort_scores(agent, start, end) -> list[float]:
    """Peers = agents of the same head. Without a head the agent is alone in the cohort (percentile is then meaningless)."""
    peers = MyUser.objects.filter(role=MyUser.Role.AGENT, is_active=True, reporting_to=agent.reporting_to) if agent.reporting_to_id else [agent]
    return [s for s in (_mean_score(p, start, end) for p in peers) if s is not None]


def format_period(start: date, end: date) -> str:
    def fmt(d):
        return f"{d:%b} {d.day}"
    return f"{fmt(start)} – {fmt(end)}, {end.year}"


def generate_report(agent, report_type: str, start: date | None, end: date | None, requested_by, llm: LLMClient | None = None):
    if report_type not in Report.Type.values:
        raise ReportError("report_type must be 'weekly' or 'monthly'.")
    start, end = resolve_period(report_type, start, end)
    length = (end - start).days + 1
    previous_score = _mean_score(agent, start - timedelta(days=length), start - timedelta(days=1))

    data = reporting.build_report(_records(agent, start, end), previous_score, _cohort_scores(agent, start, end))
    # Bounded: a report request must never hang for minutes because the LLM provider is slow.
    data.update(report_summary.summarize_period(data, llm or LLMClient(max_attempts=2, timeout=20)))
    data["period"] = format_period(start, end)

    report, created = Report.objects.update_or_create(
        agent=agent, type=report_type, period_start=start, period_end=end,
        defaults={"data": data, "generated_by": requested_by})
    return report, created
