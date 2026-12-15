"""
Turns the raw AI outputs of ONE call into the numbers the dashboard shows. Pure arithmetic: no AI, no network, no Django.

Why a separate, boring step instead of "ask the LLM for a score"?
  - A number an LLM invents is not reproducible and cannot be explained. A formula can: every point is traceable.
  - We can change a weight in one place and re-compute every old call from the stored results.

Everything returns its COMPONENTS next to the total, so the UI (and an interviewer) can answer "why 4.1?".
"""

# The dashboard shows three skills (see frontend demoData: Empathy, Professionalism, Problem Solving).
# The LLM rubric has six criteria; this table says which criteria feed which dashboard skill.
SKILLS = {
    "Empathy": ("empathy",),
    "Professionalism": ("professionalism", "greeting", "closing"),
    "Problem Solving": ("problem_understanding", "solution_clarity"),
}

# Weights of the call quality score (they must add up to 1).
QUALITY_WEIGHTS = {"behavioral": 0.5, "rubric": 0.5}

# Estimated CSAT = BASE + sum of effects, clamped to 1..5. Each effect is small and has a clear meaning.
CSAT_BASE = 3.0
CSAT_SENTIMENT_WEIGHT = 1.0   # customer sentiment is in -1..+1
CSAT_RESOLUTION_EFFECT = {"resolved": 0.6, "unresolved": -0.6, "unclear": 0.0}
CSAT_TRAJECTORY_EFFECT = {"improved": 0.3, "stable": 0.0, "worsened": -0.3, "unknown": 0.0}
CSAT_RUBRIC_WEIGHT = 0.25     # applied to (mean rubric score - 3), so a mean of 5 gives +0.5
CSAT_METHOD = "rules_v1"


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def skill_scores(rubric: list[dict]) -> dict[str, int]:
    """Rubric (1-5 per criterion) -> dashboard skills on 0-100. A skill with no evidence is left out, not guessed."""
    out = {}
    for skill, criteria in SKILLS.items():
        values = [item["score"] * 20 for item in rubric if item.get("criterion") in criteria]
        if values:
            out[skill] = round(_mean(values))
    return out


def rubric_mean(rubric: list[dict]) -> float | None:
    return _mean([item["score"] for item in rubric])


def quality_score(behavioral: float | None, rubric: list[dict]) -> dict:
    """
    0-100. Blend of the rule-based behavioural score and the LLM rubric (x20). If one source is missing the other
    carries the whole score (weights renormalised) and `components` shows exactly what was used.
    """
    parts = []
    if behavioral:  # 0.0 means "could not be computed" in behavior.py
        parts.append(("behavioral", float(behavioral), QUALITY_WEIGHTS["behavioral"]))
    mean = rubric_mean(rubric)
    if mean is not None:
        parts.append(("rubric", mean * 20, QUALITY_WEIGHTS["rubric"]))
    if not parts:
        return {"score": None, "components": []}
    total_weight = sum(w for _, _, w in parts)
    score = sum(v * w for _, v, w in parts) / total_weight
    return {"score": round(score, 1),
            "components": [{"name": n, "value": round(v, 1), "weight": round(w / total_weight, 2)} for n, v, w in parts]}


def estimate_csat(sentiment: dict | None, resolution: str | None = None, rubric: list[dict] | None = None) -> dict:
    """
    ESTIMATED customer satisfaction on the usual 1-5 scale. It is NOT a trained model: we have no real CSAT answers to
    learn from. It is a transparent rule over signals that really correlate with satisfaction. Say so in the README.
    """
    if not sentiment or sentiment.get("overall") in (None, "unknown"):
        return {"score": None, "label": "Estimated CSAT", "method": CSAT_METHOD, "components": []}

    components = [{"name": "base", "effect": CSAT_BASE},
                  {"name": "customer_sentiment", "effect": round(sentiment["score"] * CSAT_SENTIMENT_WEIGHT, 2)},
                  {"name": "trajectory", "effect": CSAT_TRAJECTORY_EFFECT.get(sentiment.get("trajectory"), 0.0)}]
    if resolution in CSAT_RESOLUTION_EFFECT:
        components.append({"name": "resolution", "effect": CSAT_RESOLUTION_EFFECT[resolution]})
    mean = rubric_mean(rubric or [])
    if mean is not None:
        components.append({"name": "agent_rubric", "effect": round((mean - 3) * CSAT_RUBRIC_WEIGHT, 2)})

    raw = sum(c["effect"] for c in components)
    return {"score": round(min(5.0, max(1.0, raw)), 1), "label": "Estimated CSAT", "method": CSAT_METHOD, "components": components}


def score_call(stages: dict) -> dict:
    """Reads the finished `stages` of the pipeline and returns the call-level numbers. Missing stages are simply skipped."""
    behavioral = (stages.get("behavioral") or {}).get("analysis", {}).get("behavioral_score")
    sentiment = (stages.get("sentiment") or {}).get("summary")
    llm = (stages.get("llm") or {}).get("analysis") or {}
    rubric = llm.get("rubric") or []

    return {
        "quality": quality_score(behavioral, rubric),
        "skills": skill_scores(rubric),
        "csat": estimate_csat(sentiment, llm.get("resolution"), rubric),
        "sources": {"behavioral": bool(behavioral), "sentiment": bool(sentiment), "llm": bool(llm)},
    }
