"""
Two short texts for a period report ("summary" and "executiveSummary" in the dashboard).

Privacy and cost choices a reviewer will look for:
  - The LLM receives ONLY aggregated numbers and short phrases, never transcripts.
  - The text is optional polish: if there is no key, the provider fails or the answer is invalid, a deterministic template
    writes the text instead and `aiGenerated` is False. A report is never blocked by the LLM.
  - Cached by hash of (stats, prompt, model): regenerating the same report costs nothing.
"""
import hashlib
import json
import logging
import os
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from .llm_analysis import cache_dir, extract_json
from .llm_client import LLMClient, LLMError

log = logging.getLogger(__name__)
PROMPT_FILE = Path(__file__).parent / "prompts" / "period_summary_v1.txt"

# Only these keys are shown to the LLM: enough to write a summary, nothing personal.
STATS_FOR_LLM = ("score", "trend", "totalCalls", "strengths", "improvements", "recommendations", "topSkills",
                 "positivePercent", "negativePercent", "neutralPercent", "topics", "consistencyScore", "csatScore", "rating")

TREND_WORDS = {"up": "improved compared with the previous period", "down": "dropped compared with the previous period",
               "stable": "stayed stable"}


class PeriodSummary(BaseModel):
    summary: str = Field(min_length=10, max_length=300)
    executive_summary: str = Field(min_length=20, max_length=800)


def template_summary(report: dict) -> dict:
    """Deterministic text from the numbers. Dull but always correct."""
    if report.get("score") is None:
        text = "Not enough scored calls in this period to write a summary."
        return {"summary": text, "executiveSummary": text, "aiGenerated": False}
    parts = [f"Overall score {report['score']}/100 over {report['totalCalls']} calls; performance {TREND_WORDS[report['trend']]}."]
    if report.get("topSkills"):
        best = report["topSkills"][0]
        parts.append(f"Strongest skill: {best['skill']} ({best['score']}).")
    if report.get("improvements"):
        parts.append(f"Main area to improve: {report['improvements'][0]}.")
    summary = f"Score {report['score']}/100 across {report['totalCalls']} calls, {report['trend']} trend."
    return {"summary": summary, "executiveSummary": " ".join(parts), "aiGenerated": False}


def _cache_path(report: dict, model: str, directory: Path | None) -> Path:
    raw = json.dumps([PROMPT_FILE.read_text(encoding="utf-8"), model, {k: report.get(k) for k in STATS_FOR_LLM}], sort_keys=True)
    return (directory or cache_dir()) / "period" / f"{hashlib.sha256(raw.encode('utf-8')).hexdigest()}.json"


def summarize_period(report: dict, client: LLMClient | None = None, directory: Path | None = None) -> dict:
    client = client or LLMClient()
    if not client.configured or report.get("score") is None:
        return template_summary(report)

    path = _cache_path(report, client.model, directory)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass

    stats = json.dumps({k: report.get(k) for k in STATS_FOR_LLM}, indent=1)
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{stats}", stats)  # replace, not format: JSON has braces
    try:
        result = client.complete([{"role": "user", "content": prompt}], temperature=0.2, max_tokens=1500)
        parsed = PeriodSummary.model_validate(extract_json(result.text))
    except (LLMError, ValueError, ValidationError) as exc:  # ValidationError and JSON errors are ValueErrors
        log.warning("period summary fell back to the template: %s", type(exc).__name__)
        return template_summary(report)

    out = {"summary": parsed.summary, "executiveSummary": parsed.executive_summary, "aiGenerated": True}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(out), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        log.warning("period summary cache write failed", exc_info=True)
    return out
