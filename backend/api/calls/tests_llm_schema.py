import json

from django.test import SimpleTestCase
from pydantic import ValidationError

from ai import llm_schema as L

TRANSCRIPT = "Hello, thanks for calling. I was charged twice this month! I understand, let me fix that right now."


def valid(**over):
    data = {
        "summary": "The customer was charged twice and the agent fixed it.",
        "intent": "billing", "resolution": "resolved", "resolution_reason": "Agent corrected the charge.",
        "rubric": [{"criterion": "empathy", "score": 4, "evidence": "I understand"}],
        "strengths": ["Clear greeting"], "improvements": ["Did not confirm the refund amount"],
        "coaching": ["Confirm the refund amount out loud."],
    }
    data.update(over)
    return data


class CallAnalysisContractTests(SimpleTestCase):
    def test_valid_payload_parses_from_json(self):
        a = L.CallAnalysis.model_validate_json(json.dumps(valid()))
        self.assertEqual((a.intent, a.resolution, a.rubric[0].score), ("billing", "resolved", 4))

    def test_score_outside_1_to_5_is_rejected(self):
        for bad in (0, 6):
            with self.assertRaises(ValidationError):
                L.CallAnalysis(**valid(rubric=[{"criterion": "empathy", "score": bad, "evidence": "I understand"}]))

    def test_unknown_intent_or_criterion_is_rejected(self):
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**valid(intent="weather"))
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**valid(rubric=[{"criterion": "humour", "score": 3, "evidence": "ha ha"}]))

    def test_extra_fields_are_rejected(self):
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**valid(mood="happy"))

    def test_evidence_is_mandatory(self):
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**valid(rubric=[{"criterion": "empathy", "score": 4}]))

    def test_at_most_three_coaching_tips(self):
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**valid(coaching=["a", "b", "c", "d"]))

    def test_strengths_and_improvements_are_required_and_limited(self):
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**{k: v for k, v in valid().items() if k != "strengths"})
        with self.assertRaises(ValidationError):
            L.CallAnalysis(**valid(improvements=["a", "b", "c", "d"]))
        self.assertEqual(L.CallAnalysis(**valid(strengths=[], improvements=[])).strengths, [])

    def test_criteria_constant_matches_the_literal(self):
        self.assertEqual(set(L.CRITERIA), set(L.Criterion.__args__))


class EvidenceGroundingTests(SimpleTestCase):
    def test_real_quote_is_grounded_even_with_different_punctuation_and_case(self):
        a = L.CallAnalysis(**valid(rubric=[{"criterion": "empathy", "score": 4, "evidence": "I UNDERSTAND let me fix that"}]))
        self.assertEqual(L.ungrounded_evidence(a, TRANSCRIPT), [])

    def test_invented_quote_is_reported(self):
        a = L.CallAnalysis(**valid(rubric=[{"criterion": "empathy", "score": 5, "evidence": "I am so sorry for the trouble"}]))
        self.assertEqual(L.ungrounded_evidence(a, TRANSCRIPT), ["I am so sorry for the trouble"])

    def test_duplicate_criteria_are_detected(self):
        item = {"criterion": "empathy", "score": 4, "evidence": "I understand"}
        self.assertEqual(L.duplicate_criteria(L.CallAnalysis(**valid(rubric=[item, item]))), ["empathy"])


class PromptFileTests(SimpleTestCase):
    def test_prompt_has_both_placeholders_and_no_secrets(self):
        from pathlib import Path
        text = (Path(L.__file__).parent / "prompts" / "call_analysis_v1.txt").read_text(encoding="utf-8")
        self.assertIn("{schema}", text)
        self.assertIn("{transcript}", text)
        self.assertNotIn("gsk_", text)

    def test_json_schema_can_be_generated_for_the_prompt(self):
        schema = L.CallAnalysis.model_json_schema()
        self.assertIn("rubric", schema["properties"])
