"""
The LLM stage: transcript turns in -> validated CallAnalysis out.

Flow (each line is one defence against LLMs being unreliable):
  1. Build the prompt from the versioned file + the JSON schema of our contract.
  2. Ask the model for JSON.
  3. Parse + validate with Pydantic. If it fails, ask ONCE more, showing the model its own error ("repair").
  4. Drop rubric items whose quote is not in the transcript (hallucinated evidence) and report how many.
  5. Still invalid after the repair -> raise AnalysisError. The pipeline isolates that failure: the call keeps its
     transcript, behaviour and sentiment results (same idea as the other optional stages).
"""
import hashlib
import json
import logging
import os
import re
import tempfile
from pathlib import Path

from pydantic import ValidationError

from .contract import Turn
from .llm_client import LLMClient, LLMError
from .llm_schema import CallAnalysis, duplicate_criteria, ungrounded_evidence

log = logging.getLogger(__name__)

PROMPT_VERSION = "call_analysis_v1"
PROMPT_FILE = Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.txt"


class AnalysisError(Exception):
    """The model never produced a valid analysis. Safe to show: contains no transcript text."""


def format_transcript(turns: list[Turn]) -> str:
    return "\n".join(f"{t.role.upper()}: {t.text.strip()}" for t in turns if t.text.strip())


def build_messages(turns: list[Turn]) -> list[dict]:
    schema = json.dumps(CallAnalysis.model_json_schema(), indent=1)
    # str.replace, not str.format: transcripts and schemas are full of { } characters
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{schema}", schema).replace("{transcript}", format_transcript(turns))
    return [{"role": "user", "content": prompt}]


def extract_json(text: str) -> dict:
    """Models sometimes wrap JSON in ```json fences or add a sentence before it. Take the outermost {...}."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in the answer")
    return json.loads(text[start:end + 1])


def parse_analysis(text: str) -> CallAnalysis:
    analysis = CallAnalysis.model_validate(extract_json(text))
    dups = duplicate_criteria(analysis)
    if dups:
        raise ValueError(f"criterion given more than once: {dups}")
    return analysis


def _short_error(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()[:5])
    return str(exc)[:300]


def analyze_call(turns: list[Turn], client: LLMClient | None = None) -> dict:
    client = client or LLMClient()
    messages = build_messages(turns)
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "latency_ms": 0, "calls": 0}
    analysis, error = None, ""

    for repair in (False, True):
        result = client.complete(messages)
        usage["calls"] += 1
        for k in ("prompt_tokens", "completion_tokens", "latency_ms"):
            usage[k] += getattr(result, k)
        try:
            analysis = parse_analysis(result.text)
            break
        except (ValueError, ValidationError) as exc:  # ValidationError and JSONDecodeError are ValueErrors
            error = _short_error(exc)
            messages = messages + [
                {"role": "assistant", "content": result.text},
                {"role": "user", "content": f"Your answer was invalid: {error}. Return ONLY the corrected JSON object."},
            ]
    if analysis is None:
        raise AnalysisError(f"The model did not return a valid analysis after a repair attempt ({error}).")

    bad = set(ungrounded_evidence(analysis, format_transcript(turns)))
    analysis.rubric = [r for r in analysis.rubric if r.evidence not in bad]

    return {
        "analysis": analysis.model_dump(),
        "dropped_ungrounded": len(bad),
        "repaired": usage["calls"] > 1,
        "prompt_version": PROMPT_VERSION,
        "model": result.model,
        "usage": usage,
    }


# ── Cache: the same call must never be paid for twice ──

def is_configured() -> bool:
    return LLMClient().configured


def cache_dir() -> Path:
    # Docker: HF_HOME=/models is a persistent volume, so the cache survives container rebuilds.
    return Path(os.getenv("LLM_CACHE_DIR") or Path(os.getenv("HF_HOME") or tempfile.gettempdir()) / "llm_cache")


def cache_key(turns: list[Turn], model: str) -> str:
    """
    Everything that can change the answer is part of the key: the transcript, the model and the prompt text.
    Edit the prompt (or switch model) and the old entries are simply never found again - no manual invalidation.
    """
    prompt_hash = hashlib.sha256(PROMPT_FILE.read_bytes()).hexdigest()
    raw = json.dumps([PROMPT_VERSION, prompt_hash, model, format_transcript(turns)], ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def analyze_cached(turns: list[Turn], client: LLMClient | None = None, directory: Path | None = None) -> dict:
    client = client or LLMClient()
    path = (directory or cache_dir()) / f"{cache_key(turns, client.model)}.json"

    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        cached["cache"] = "hit"
        cached["usage"] = {"prompt_tokens": 0, "completion_tokens": 0, "latency_ms": 0, "calls": 0}  # a hit costs nothing
        log.info("llm cache hit key=%s", path.stem[:12])
        return cached
    except (OSError, ValueError):  # missing OR corrupt file: both just mean "not cached"
        pass

    out = analyze_call(turns, client)
    out["cache"] = "miss"
    log.info("llm analysis model=%s calls=%d prompt_tokens=%d completion_tokens=%d latency_ms=%d repaired=%s dropped=%d",
             out["model"], out["usage"]["calls"], out["usage"]["prompt_tokens"], out["usage"]["completion_tokens"],
             out["usage"]["latency_ms"], out["repaired"], out["dropped_ungrounded"])
    try:  # a cache that cannot be written must never fail the analysis
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(out), encoding="utf-8")
        tmp.replace(path)  # atomic: a second worker never reads a half-written file
    except OSError:
        log.warning("llm cache write failed", exc_info=True)
    return out
