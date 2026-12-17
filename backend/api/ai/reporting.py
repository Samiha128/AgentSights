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
EXCELLENT_SCORE = 80   # score distribution buckets: >= 80 excellent, 60-79 good, < 60 needs work
NEEDS_WORK_SCORE = 60
MAX_REVIEW = 5         # how many calls the "calls to review" list shows


def call_record(stages: dict, scores: dict, date: str, duration_sec: int, call_id: int | None = None) -> dict:
    """The few numbers a report needs from one finished call."""
    llm = (stages.get("llm") or {}).get("analysis") or {}
    sentiment = (stages.get("sentiment") or {}).get("summary") or {}
    behavior = (stages.get("behavioral") or {}).get("analysis") or {}
    return {
        "call_id": call_id, "resolution": llm.get("resolution"), "trajectory": sentiment.get("trajectory"),
        "talk_ratio": (behavior.get("words_per_minute") or {}).get("talk_ratio"),
        "longest_silence": (behavior.get("silence_analysis") or {}).get("longest_silence"),
        "agent_interruptions": (behavior.get("interruption_analysis") or {}).get("agent_interruptions"),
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


def _mean(values: list[float], digits: int = 1) -> float | None:
    return round(sum(values) / len(values), digits) if values else None


def calls_to_review(records: list[dict]) -> list[dict]:
    """Calls a manager should open first: low score, unresolved, or a customer who ended worse than they started."""
    found = []
    for r in records:
        reasons = []
        if r["score"] is not None and r["score"] < NEEDS_WORK_SCORE:
            reasons.append("low score")
        if r.get("resolution") == "unresolved":
            reasons.append("unresolved")
        if r.get("trajectory") == "worsened":
            reasons.append("customer sentiment worsened")
        if reasons:
            found.append({"callId": r.get("call_id"), "date": r["date"], "score": r["score"], "reasons": reasons})
    found.sort(key=lambda c: (len(c["reasons"]) * -1, c["score"] if c["score"] is not None else 101))
    return found[:MAX_REVIEW]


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

    resolutions = [r.get("resolution") for r in records if r.get("resolution") in ("resolved", "unresolved", "unclear")]
    trajectories = [r.get("trajectory") for r in records if r.get("trajectory") in ("improved", "stable", "worsened")]
    interruptions = [r["agent_interruptions"] for r in records if r.get("agent_interruptions") is not None]

    return {
        "resolutionRate": round(100 * resolutions.count("resolved") / len(resolutions)) if resolutions else None,
        "resolvedCalls": resolutions.count("resolved"),
        "unresolvedCalls": len(resolutions) - resolutions.count("resolved"),
        "sentimentShift": {"improved": trajectories.count("improved"), "stable": trajectories.count("stable"),
                           "worsened": trajectories.count("worsened"), "tracked": len(trajectories)},
        "avgTalkRatio": _mean([r["talk_ratio"] for r in records if r.get("talk_ratio") is not None], 2),
        "avgLongestSilence": _mean([r["longest_silence"] for r in records if r.get("longest_silence") is not None]),
        "interruptionsPerCall": _mean(interruptions, 1),
        "scoreDistribution": {"excellent": sum(1 for x in scored if x >= EXCELLENT_SCORE),
                              "good": sum(1 for x in scored if NEEDS_WORK_SCORE <= x < EXCELLENT_SCORE),
                              "needsWork": sum(1 for x in scored if x < NEEDS_WORK_SCORE)},
        "callsToReview": calls_to_review(records),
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
