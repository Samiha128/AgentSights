"""
Weekly / monthly report for ONE agent, built from the per-call results. Pure functions: the API layer (Phase 4) loads
the calls and the previous period; this module only does the maths. The output keys match the frontend's
`DemoAgentReport` so the screens can be connected without translation.
"""
from collections import Counter
from statistics import pstdev

from .scoring import SKILLS

INTENT_LABELS = {
    "billing": "Billing", "technical_issue": "Technical issue", "cancellation": "Cancellation", "account_access": "Account access",
    "product_question": "Product question", "complaint": "Complaint", "other": "Other",
}
TREND_DELTA = 2.0      # points of score between two periods to call it up/down
INTERNAL_DELTA = 3.0   # points between first and second half of the period (used when there is no previous period)
TOP_ITEMS = 3


def call_record(stages: dict, scores: dict, date: str, duration_sec: int) -> dict:
    """The few numbers a report needs from one finished call."""
    llm = (stages.get("llm") or {}).get("analysis") or {}
    sentiment = (stages.get("sentiment") or {}).get("summary") or {}
    return {
        "date": date, "duration": duration_sec,
        "score": scores["quality"]["score"], "csat": scores["csat"]["score"], "skills": scores["skills"],
        "sentiment": sentiment.get("overall"), "intent": llm.get("intent"),
        "strengths": llm.get("strengths", []), "improvements": llm.get("improvements", []), "coaching": llm.get("coaching", []),
    }


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def top_items(lists: list[list[str]], limit: int = TOP_ITEMS) -> list[str]:
    """Most repeated sentences first (LLM wording varies, so only identical ones merge); ties keep first-seen order."""
    counts, first = Counter(), {}
    for items in lists:
        for item in items:
            key = _norm(item)
            counts[key] += 1
            first.setdefault(key, item.strip())
    order = sorted(counts, key=lambda k: (-counts[k], list(first).index(k)))
    return [first[k] for k in order[:limit]]


def consistency(scores: list[float]) -> int | None:
    """100 = every call scored the same. Each point of standard deviation costs 2 points."""
    return None if len(scores) < 2 else round(max(0.0, 100 - 2 * pstdev(scores)))


def percentile(score: float, cohort: list[float]) -> int | None:
    """Share of the cohort (e.g. all agents of the same team and period) scoring at or below this score."""
    return None if not cohort else round(100 * sum(1 for c in cohort if c <= score) / len(cohort))


def rating(score: float | None) -> str:
    return "unknown" if score is None else "excellent" if score >= 85 else "good" if score >= 70 else "fair" if score >= 55 else "needs_improvement"


def trend(scores: list[float], previous_score: float | None) -> str:
    if previous_score is not None and scores:
        delta, limit = sum(scores) / len(scores) - previous_score, TREND_DELTA
    elif len(scores) >= 4:
        mid = len(scores) // 2
        delta, limit = sum(scores[mid:]) / (len(scores) - mid) - sum(scores[:mid]) / mid, INTERNAL_DELTA
    else:
        return "stable"
    return "up" if delta >= limit else "down" if delta <= -limit else "stable"


def build_report(records: list[dict], previous_score: float | None = None, cohort_scores: list[float] | None = None) -> dict:
    """`records` must be sorted by date (oldest first). Calls without a score still count in totals but not in averages."""
    scored = [r["score"] for r in records if r["score"] is not None]
    csats = [r["csat"] for r in records if r["csat"] is not None]
    sentiments = [r["sentiment"] for r in records if r["sentiment"] in ("positive", "neutral", "negative")]
    durations = [r["duration"] for r in records if r["duration"]]

    def pct(label):
        return round(100 * sentiments.count(label) / len(sentiments)) if sentiments else 0

    score = round(sum(scored) / len(scored)) if scored else None
    topics = Counter(INTENT_LABELS.get(r["intent"], r["intent"]) for r in records if r["intent"])
    skill_means = []
    for skill in SKILLS:
        values = [r["skills"][skill] for r in records if skill in r["skills"]]
        if values:
            skill_means.append({"skill": skill, "score": round(sum(values) / len(values))})

    return {
        "score": score,
        "trend": trend(scored, previous_score),
        "totalCalls": len(records),
        "avgDuration": round(sum(durations) / len(durations)) if durations else 0,
        "strengths": top_items([r["strengths"] for r in records]),
        "improvements": top_items([r["improvements"] for r in records]),
        "recommendations": top_items([r["coaching"] for r in records]),
        "topSkills": sorted(skill_means, key=lambda s: -s["score"]),
        "positivePercent": pct("positive"), "negativePercent": pct("negative"), "neutralPercent": pct("neutral"),
        "topics": [{"topic": t, "count": c} for t, c in topics.most_common(5)],
        "consistencyScore": consistency(scored),
        "percentile": percentile(score, cohort_scores or []) if score is not None else None,
        "csatScore": round(sum(csats) / len(csats), 1) if csats else None,
        "rating": rating(score),
    }
