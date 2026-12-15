"""
Sentiment of ONE customer turn judged by an LLM, as a classifier with the same shape as the local models:
list[str] -> list[{"label", "score"}]. This lets the benchmark compare the LLM and the small local model on exactly
the same turns with exactly the same metrics (samples/compare_sentiment.py, spec `llm:<model>`).

Each turn is judged alone (that is the labelling rule in samples/LABELING_GUIDELINE.md), so one API call per turn.
Answers are cached on disk by (model, prompt, text): re-running a benchmark costs nothing and is reproducible.
"""
import hashlib
import json
import logging
from pathlib import Path

from .llm_analysis import cache_dir, extract_json
from .llm_client import LLMClient

log = logging.getLogger(__name__)

PROMPT_VERSION = "sentiment_v1"
PROMPT = """You label how a customer FEELS in one sentence of a customer-support phone call (speech-recognition text).
Answer with ONLY a JSON object: {"label": "negative" | "neutral" | "positive"}

Rules:
- Judge the real feeling, not the politeness. Sarcasm means the opposite of the words ("Thanks for nothing" = negative).
- A polite sentence from an unhappy customer is still negative.
- A bare "Thank you." or "Okay." with no emotion is neutral.
- A plain request or question with no emotion is neutral.
- If the sentence mixes feelings, the feeling left at the END wins.
- Judge this sentence alone.

Sentence: """


def _key(model: str, text: str) -> str:
    return hashlib.sha256(json.dumps([PROMPT_VERSION, PROMPT, model, text]).encode("utf-8")).hexdigest()


def build_llm_classifier(model_id: str | None = None, client: LLMClient | None = None, directory: Path | None = None):
    client = client or LLMClient(model=model_id)
    folder = (directory or cache_dir()) / "sentiment"

    def classify(texts: list[str]) -> list[dict]:
        out = []
        for text in texts:
            path = folder / f"{_key(client.model, text)}.json"
            try:
                out.append(json.loads(path.read_text(encoding="utf-8")))
                continue
            except (OSError, ValueError):
                pass
            result = client.complete([{"role": "user", "content": PROMPT + text}], max_tokens=400)
            try:
                label = str(extract_json(result.text).get("label", "")).lower()
            except ValueError:
                label = ""
            if label not in ("negative", "neutral", "positive"):
                log.warning("LLM sentiment returned an unusable answer; counted as neutral")
                label = "neutral"  # not cached: a retry later may do better
                out.append({"label": label, "score": 1.0})
                continue
            item = {"label": label, "score": 1.0}  # an LLM gives no probability: 1.0 means "decided", not "certain"
            try:
                folder.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(item), encoding="utf-8")
            except OSError:
                pass
            out.append(item)
        return out

    return classify
