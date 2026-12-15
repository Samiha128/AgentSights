"""
The OUTPUT CONTRACT of the LLM stage: exactly what the model must return, as Pydantic classes.

Why a contract first, before any API code?
  - The LLM returns text. Everything after it (database, dashboard, tests) needs a fixed shape.
  - Pydantic validates the JSON: wrong type, missing field, score 9 out of 1-5 -> a clear error we can retry on.
  - The same classes generate the JSON Schema we put in the prompt, so the prompt and the validator never disagree.

Evidence rule: every rubric score must quote the transcript. A score without a quote is an opinion; with a quote,
a human can check it in 2 seconds, and `ungrounded_evidence()` can check it automatically (LLMs invent quotes).
"""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# The rubric is data, not code: add a criterion here and the prompt + validation follow.
CRITERIA = ("greeting", "empathy", "problem_understanding", "solution_clarity", "professionalism", "closing")

Criterion = Literal["greeting", "empathy", "problem_understanding", "solution_clarity", "professionalism", "closing"]
Intent = Literal["billing", "technical_issue", "cancellation", "account_access", "product_question", "complaint", "other"]
Resolution = Literal["resolved", "unresolved", "unclear"]


class RubricItem(BaseModel):
    criterion: Criterion
    score: int = Field(ge=1, le=5, description="1 = very poor, 3 = acceptable, 5 = excellent")
    evidence: str = Field(min_length=3, max_length=300, description="An EXACT quote from the transcript that justifies the score")


class CallAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")  # an invented extra field is a sign the model drifted: reject it

    summary: str = Field(min_length=10, max_length=600, description="2-4 sentences: why the customer called and how it ended")
    intent: Intent
    resolution: Resolution
    resolution_reason: str = Field(max_length=300, description="One sentence explaining the resolution value")
    rubric: list[RubricItem] = Field(min_length=1, max_length=len(CRITERIA))
    # The dashboard report screens show "Strengths", "Areas for improvement" and "Recommendations" per agent.
    # Per call, the LLM provides the raw material; the report stage will aggregate it over a week/month.
    strengths: list[str] = Field(max_length=3, description="What the AGENT did well in this call (concrete, max 3)")
    improvements: list[str] = Field(max_length=3, description="What the AGENT should do better in this call (concrete, max 3)")
    coaching: list[str] = Field(max_length=3, description="At most 3 concrete, actionable recommendations for next calls")


def _norm(text: str) -> str:
    """Lowercase, strip punctuation, collapse spaces: Whisper punctuation must not make a true quote look false."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def ungrounded_evidence(analysis: CallAnalysis, transcript_text: str) -> list[str]:
    """Quotes that do NOT appear in the transcript (possible hallucinations). Empty list = everything is grounded."""
    haystack = _norm(transcript_text)
    return [item.evidence for item in analysis.rubric if _norm(item.evidence) not in haystack]


def duplicate_criteria(analysis: CallAnalysis) -> list[str]:
    seen, dups = set(), []
    for item in analysis.rubric:
        if item.criterion in seen:
            dups.append(item.criterion)
        seen.add(item.criterion)
    return dups
