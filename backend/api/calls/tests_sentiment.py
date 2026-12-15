import importlib.util
import json
from pathlib import Path

from django.test import SimpleTestCase

from ai import sentiment as S
from ai.contract import Turn

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def T(role, text="hello"):
    return Turn(speaker=role, role=role, start=0.0, end=1.0, text=text)


def classifier_from(labels, score=0.9):
    """Classifier mzyf: kayrje3 l labels l-lli 3tinah b tartib, bla model."""
    return lambda texts: [{"label": lab, "score": score} for lab in labels[: len(texts)]]


def per_turn(*labels, score=0.9):
    """Customer turns jahzin l summarize()."""
    return [{"index": i, "role": "customer", "label": lab, "score": score} for i, lab in enumerate(labels)]


class ClassifyTurnsTests(SimpleTestCase):
    def test_one_prediction_per_turn_in_order(self):
        turns = [T("agent"), T("customer"), T("customer")]
        out = S.classify_turns(turns, classifier_from(["neutral", "negative", "positive"]))
        self.assertEqual([o["label"] for o in out], ["neutral", "negative", "positive"])
        self.assertEqual([o["role"] for o in out], ["agent", "customer", "customer"])
        self.assertEqual([o["index"] for o in out], [0, 1, 2])

    def test_texts_are_sent_in_one_batch(self):
        calls = []

        def spy(texts):
            calls.append(list(texts))
            return [{"label": "neutral", "score": 1.0}] * len(texts)

        S.classify_turns([T("agent", "a"), T("customer", "b")], spy)
        self.assertEqual(calls, [["a", "b"]])  # appel wa7ed, machi wa7ed l kol turn

    def test_no_turns_does_not_even_load_the_model(self):
        self.assertEqual(S.classify_turns([], classifier=None), [])

    def test_unknown_label_becomes_neutral(self):
        out = S.classify_turns([T("customer")], classifier_from(["LABEL_7"]))
        self.assertEqual(out[0]["label"], "neutral")

    def test_label_case_is_normalised(self):
        out = S.classify_turns([T("customer")], classifier_from(["Negative"]))
        self.assertEqual(out[0]["label"], "negative")


class SummaryTests(SimpleTestCase):
    def test_no_customer_turns_is_unknown(self):
        r = S.summarize([{"index": 0, "role": "agent", "label": "positive", "score": 1.0}])
        self.assertEqual((r["overall"], r["trajectory"], r["customer_turns"]), ("unknown", "unknown", 0))

    def test_agent_turns_are_ignored(self):
        mixed = per_turn("negative", "negative") + [{"index": 9, "role": "agent", "label": "positive", "score": 1.0}] * 5
        self.assertEqual(S.summarize(mixed)["overall"], "negative")

    def test_overall_follows_the_mean(self):
        self.assertEqual(S.summarize(per_turn("positive", "positive", "neutral"))["overall"], "positive")
        self.assertEqual(S.summarize(per_turn("negative", "negative", "neutral"))["overall"], "negative")
        self.assertEqual(S.summarize(per_turn("positive", "negative"))["overall"], "neutral")

    def test_low_confidence_counts_less(self):
        """Negative b 30% mashi bhal negative b 95%: ma kaykhrjch call mn neutral."""
        self.assertEqual(S.summarize(per_turn("negative", score=0.2))["overall"], "neutral")
        self.assertEqual(S.summarize(per_turn("negative", score=0.95))["overall"], "negative")

    def test_trajectory_improved(self):
        r = S.summarize(per_turn("negative", "negative", "positive", "positive"))
        self.assertEqual(r["trajectory"], "improved")
        self.assertLess(r["first_half"], r["second_half"])

    def test_trajectory_worsened(self):
        self.assertEqual(S.summarize(per_turn("positive", "neutral", "negative", "negative"))["trajectory"], "worsened")

    def test_trajectory_stable(self):
        self.assertEqual(S.summarize(per_turn("negative", "negative", "negative"))["trajectory"], "stable")

    def test_single_turn_cannot_have_a_trajectory(self):
        r = S.summarize(per_turn("negative"))
        self.assertEqual(r["trajectory"], "stable")
        self.assertIsNone(r["first_half"])

    def test_counts_negative_turns(self):
        self.assertEqual(S.summarize(per_turn("negative", "neutral", "negative"))["negative_turns"], 2)


class AnalyzeSentimentTests(SimpleTestCase):
    def test_result_shape_is_json_serialisable(self):
        r = S.analyze_sentiment([T("agent"), T("customer")], classifier_from(["neutral", "negative"]))
        self.assertEqual(set(r), {"turns", "summary"})
        json.dumps(r)


class TruthLabelsTests(SimpleTestCase):
    """L labels f samples/*.truth.json: ila chi wa7ed tkhrb, eval kaywlli bla ma3na."""

    def test_every_customer_turn_is_labelled_and_agent_turns_are_not(self):
        for path in SAMPLES.glob("*.truth.json"):
            for turn in json.loads(path.read_text(encoding="utf-8"))["turns"]:
                if turn["speaker"] == "customer":
                    self.assertIn(turn.get("sentiment"), S.LABELS, f"{path.name}: {turn['text']}")
                else:
                    self.assertNotIn("sentiment", turn)


def _load_compare_script():
    """samples/ machi package: kan7mlo script b path. Fih ghir stdlib f l-fo9, donc ma kay7mlch torch."""
    spec = importlib.util.spec_from_file_location("compare_sentiment", SAMPLES / "compare_sentiment.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CompareScriptTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.m = _load_compare_script()

    def test_emotion_mapping(self):
        self.assertEqual([self.m.map_emotion(x) for x in ("anger", "fear", "joy", "surprise", "neutral", "weird")],
                         ["negative", "negative", "positive", "neutral", "neutral", "neutral"])

    def test_stars_mapping(self):
        self.assertEqual([self.m.map_stars(x) for x in ("1 star", "2 stars", "3 stars", "4 stars", "5 stars")],
                         ["negative", "negative", "neutral", "positive", "positive"])

    def test_perfect_prediction(self):
        r = self.m.metrics(["negative", "neutral", "positive"], ["negative", "neutral", "positive"])
        self.assertEqual((r["accuracy"], r["macro_f1"], r["negative_recall"]), (1.0, 1.0, 1.0))

    def test_always_negative_baseline_misses_the_other_classes(self):
        r = self.m.metrics(["negative", "neutral", "positive", "negative"], ["negative"] * 4)
        self.assertEqual(r["accuracy"], 0.5)
        self.assertEqual(r["negative_recall"], 1.0)  # recall wa7do ma kafich: baseline kaykhdi hna
        self.assertLess(r["macro_f1"], 0.4)  # macro-F1 hiya li kat-kshf lbaseline

    def test_negative_recall_counts_missed_angry_customers(self):
        r = self.m.metrics(["negative", "negative", "neutral"], ["negative", "neutral", "neutral"])
        self.assertEqual(r["negative_recall"], 0.5)

    def test_eval_set_comes_from_truth_files(self):
        texts, truth = self.m.load_eval()
        self.assertEqual(len(texts), len(truth))
        self.assertTrue(set(truth) <= set(self.m.LABELS))
