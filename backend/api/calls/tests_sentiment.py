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


class ModelSpecTests(SimpleTestCase):
    """Pure logic around the model spec: no model, no torch."""

    def test_parse_spec_with_kind_and_revision(self):
        self.assertEqual(S.parse_spec("zeroshot:org/model@abc123"), ("zeroshot", "org/model", "abc123"))

    def test_parse_spec_without_kind_is_a_plain_classifier(self):
        self.assertEqual(S.parse_spec("org/model"), ("classifier", "org/model", None))

    def test_parse_spec_rejects_unknown_kind(self):
        with self.assertRaises(ValueError):
            S.parse_spec("magic:org/model")

    def test_default_model_resolves_to_a_valid_spec(self):
        self.assertIn(S.parse_spec(S.resolve_spec())[0], ("classifier", "emotion", "stars", "zeroshot", "llm"))

    def test_auto_uses_the_llm_only_when_a_key_exists(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"LLM_API_KEY": "", "LLM_MODEL": ""}):
            self.assertEqual(S.resolve_spec("auto"), S.LOCAL_FALLBACK)
        with mock.patch.dict(os.environ, {"LLM_API_KEY": "k", "LLM_MODEL": ""}):
            self.assertEqual(S.resolve_spec("auto"), "llm:openai/gpt-oss-120b")
        with mock.patch.dict(os.environ, {"LLM_API_KEY": "k", "LLM_MODEL": "other/model"}):
            self.assertEqual(S.resolve_spec("auto"), "llm:other/model")

    def test_an_explicit_spec_is_never_overridden(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"LLM_API_KEY": "k"}):
            self.assertEqual(S.resolve_spec("zeroshot:a/b"), "zeroshot:a/b")

    def test_zeroshot_uses_the_top_label_and_its_score(self):
        raw = [{"labels": ["angry or frustrated", "calm and neutral", "satisfied or happy"], "scores": [0.7, 0.2, 0.1]},
               {"labels": ["satisfied or happy", "calm and neutral", "angry or frustrated"], "scores": [0.6, 0.3, 0.1]}]
        self.assertEqual(S.to_predictions("zeroshot", raw),
                         [{"label": "negative", "score": 0.7}, {"label": "positive", "score": 0.6}])

    def test_classifier_and_stars_mappings(self):
        self.assertEqual(S.to_predictions("classifier", [{"label": "Negative", "score": 0.9}, {"label": "LABEL_3", "score": 0.5}]),
                         [{"label": "negative", "score": 0.9}, {"label": "neutral", "score": 0.5}])
        self.assertEqual([p["label"] for p in S.to_predictions("stars", [{"label": "1 star", "score": 1}, {"label": "5 stars", "score": 1}])],
                         ["negative", "positive"])

    def test_production_and_benchmark_share_the_same_mappings(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("cmp_shared", SAMPLES / "compare_sentiment.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertIs(m.ZEROSHOT_LABELS, S.ZEROSHOT_LABELS)
        self.assertIs(m.map_emotion, S.map_emotion)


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
    """The benchmark script: its pure logic is tested here, the models themselves are not loaded."""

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

    def test_always_negative_baseline_looks_fine_on_accuracy_but_not_on_macro_f1(self):
        r = self.m.metrics(["negative", "neutral", "positive", "negative"], ["negative"] * 4)
        self.assertEqual(r["accuracy"], 0.5)
        self.assertEqual(r["negative_recall"], 1.0)  # recall alone is fooled by the baseline
        self.assertLess(r["macro_f1"], 0.4)  # macro-F1 is not

    def test_negative_recall_counts_missed_angry_customers(self):
        r = self.m.metrics(["negative", "negative", "neutral"], ["negative", "neutral", "neutral"])
        self.assertEqual(r["negative_recall"], 0.5)

    def test_bootstrap_is_reproducible(self):
        truth = ["negative", "neutral", "positive", "negative", "neutral", "positive"] * 2
        pred = ["negative", "neutral", "neutral", "negative", "positive", "positive"] * 2
        self.assertEqual(self.m.bootstrap_ci(truth, pred), self.m.bootstrap_ci(truth, pred))

    def test_bootstrap_interval_is_ordered_and_wide_on_few_turns(self):
        truth = ["negative", "neutral", "positive", "negative"]
        pred = ["negative", "neutral", "neutral", "positive"]
        low, high = self.m.bootstrap_ci(truth, pred)["accuracy"]
        self.assertLessEqual(low, high)
        self.assertGreater(high - low, 0.4)  # 4 turns: the number says very little, and the interval says so

    def test_bootstrap_of_a_perfect_model_has_no_spread(self):
        truth = ["negative", "neutral", "positive"]
        self.assertEqual(self.m.bootstrap_ci(truth, truth)["accuracy"], (1.0, 1.0))

    def test_words_in_span_cuts_the_transcript_into_turns(self):
        words = [{"text": "hello", "start": 0.0, "end": 0.4}, {"text": "there", "start": 0.5, "end": 0.9},
                 {"text": "bye", "start": 5.0, "end": 5.4}]
        self.assertEqual(self.m.words_in_span(words, 0.0, 1.0), "hello there")
        self.assertEqual(self.m.words_in_span(words, 4.0, 6.0), "bye")
        self.assertEqual(self.m.words_in_span(words, 2.0, 3.0), "")

    def test_turns_without_a_split_count_as_dev(self):
        records = [{"split": "dev"}, {"split": "test"}, {"split": "dev"}]
        self.assertEqual(len(self.m.select_split(records, "dev")), 2)
        self.assertEqual(len(self.m.select_split(records, "test")), 1)
        self.assertEqual(len(self.m.select_split(records, "all")), 3)

    def test_eval_set_comes_from_truth_files(self):
        records = self.m.load_eval("all")
        self.assertTrue(records)
        self.assertTrue({r["truth"] for r in records} <= set(self.m.LABELS))
        self.assertTrue(all(r["text"] for r in records))

    def test_asr_mode_uses_the_words_whisper_heard(self):
        samples = {p.name.removesuffix(".truth.json"): [] for p in SAMPLES.glob("*.truth.json")}
        first = json.loads((SAMPLES / "quick_question.truth.json").read_text(encoding="utf-8"))["turns"][1]
        middle = (first["start"] + first["end"]) / 2
        samples["quick_question"] = [{"text": "heard-this", "start": middle - 0.1, "end": middle + 0.1}]
        by_sample = {}
        for r in self.m.load_eval("all", samples):
            by_sample.setdefault(r["sample"], []).append(r["text"])
        self.assertEqual(by_sample["quick_question"][0], "heard-this")
        self.assertEqual(by_sample["billing_resolved"][0], "")  # nothing heard in that span

    def test_eval_set_fingerprint_is_stable(self):
        self.assertEqual(self.m.eval_set_fingerprint(), self.m.eval_set_fingerprint())
        self.assertEqual(len(self.m.eval_set_fingerprint()), 12)


    def test_accuracy_by_kind_shows_where_a_model_fails(self):
        records = [{"truth": "negative", "kind": "sarcasm"}, {"truth": "negative", "kind": "sarcasm"},
                   {"truth": "neutral", "kind": "plain"}]
        r = self.m.by_kind(records, ["positive", "negative", "neutral"])
        self.assertEqual(r["sarcasm"], {"turns": 2, "accuracy": 0.5})
        self.assertEqual(r["plain"], {"turns": 1, "accuracy": 1.0})

    def test_default_eval_includes_the_text_only_dataset_but_asr_mode_does_not(self):
        self.assertTrue(any(r["sample"].startswith("t") and r["sample"][1:].isdigit() for r in self.m.load_eval("all")))
        samples = {p.name.removesuffix(".truth.json"): [] for p in SAMPLES.glob("*.truth.json")}
        self.assertFalse(any(r["sample"][1:].isdigit() for r in self.m.load_eval("all", samples)))  # no audio -> no ASR


class SentimentDatasetTests(SimpleTestCase):
    """samples/sentiment_turns.json: the benchmark is only as good as this file, so the file is tested too."""

    KINDS = {"plain", "sarcasm", "polite_negative", "mixed", "short", "asr_style"}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.turns = json.loads((SAMPLES / "sentiment_turns.json").read_text(encoding="utf-8"))["turns"]

    def count(self, **where):
        return sum(all(t[k] == v for k, v in where.items()) for t in self.turns)

    def test_every_turn_is_complete_and_valid(self):
        for t in self.turns:
            self.assertEqual(set(t), {"id", "text", "sentiment", "kind", "split", "reviewed", "source"}, t.get("id"))
            self.assertIn(t["sentiment"], S.LABELS, t["id"])
            self.assertIn(t["split"], {"dev", "test"}, t["id"])
            self.assertIn(t["kind"], self.KINDS, t["id"])
            self.assertIsInstance(t["reviewed"], bool)
            self.assertTrue(t["text"].strip())

    def test_ids_are_unique(self):
        self.assertEqual(len({t["id"] for t in self.turns}), len(self.turns))

    def test_no_duplicate_text_anywhere(self):
        norm = lambda text: " ".join(text.lower().split())
        texts = [norm(t["text"]) for t in self.turns]
        for path in SAMPLES.glob("*.truth.json"):  # the audio samples count too
            texts += [norm(x["text"]) for x in json.loads(path.read_text(encoding="utf-8"))["turns"] if x["speaker"] == "customer"]
        self.assertEqual(len(texts), len(set(texts)))

    def test_dataset_is_big_enough_and_balanced_enough(self):
        self.assertGreaterEqual(len(self.turns), 90)
        for label in S.LABELS:
            self.assertGreaterEqual(self.count(sentiment=label), 25, label)
            self.assertGreaterEqual(self.count(sentiment=label, split="test"), 5, f"test split needs {label}")

    def test_hard_cases_are_present(self):
        for kind, minimum in (("sarcasm", 5), ("polite_negative", 3), ("asr_style", 5), ("mixed", 3), ("short", 3)):
            self.assertGreaterEqual(self.count(kind=kind), minimum, kind)

    def test_sarcasm_is_labelled_by_its_real_meaning(self):
        """Guideline rule 2."""
        self.assertTrue(all(t["sentiment"] == "negative" for t in self.turns if t["kind"] == "sarcasm"))

    def test_the_guideline_exists(self):
        self.assertTrue((SAMPLES / "LABELING_GUIDELINE.md").exists())
