import json
from pathlib import Path

from django.test import SimpleTestCase

from ai import behavior as B
from ai.behavior import analyze_behavior
from ai.behavior_summary import summarize_behavior
from ai.contract import Turn

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def T(role, start, end, text="hello there"):
    return Turn(speaker=role, role=role, start=start, end=end, text=text)


def words(n):
    return " ".join(["word"] * n)


class SchemaTests(SimpleTestCase):
    """المفاتيح مطابقة للمشروع المرجعي حرفيًا: أي واجهة مبنية عليه تعمل دون تعديل."""

    TOP = {"words_per_minute", "silence_analysis", "interruption_analysis", "response_time_analysis",
           "question_analysis", "active_listening", "behavioral_score", "overall_assessment"}
    WPM = {"agent_wpm", "agent_total_words", "agent_talk_time_sec", "agent_pacing", "customer_wpm",
           "customer_total_words", "customer_talk_time_sec", "customer_pacing", "talk_ratio"}
    SILENCE = {"silence_count", "total_silence_sec", "silence_percentage", "avg_silence_duration", "longest_silence", "silences"}
    INTR = {"interruption_count", "agent_interruptions", "customer_interruptions", "interruptions"}
    RESP = {"avg_agent_response_time", "avg_customer_response_time", "agent_response_assessment", "response_times"}
    QUEST = {"agent_questions", "customer_questions", "agent_question_rate", "question_pattern"}
    LISTEN = {"acknowledgment_count", "acknowledgment_rate", "listening_assessment", "acknowledgment_examples"}
    SUMMARY = {"summary", "overall_score", "overall_assessment", "pacing_analysis", "silence_analysis", "interruption_analysis",
               "response_analysis", "question_analysis", "listening_analysis", "key_issues", "key_strengths"}

    def setUp(self):
        self.r = analyze_behavior([T("agent", 0, 4, "How can I help?"), T("customer", 5, 8, "I need help"), T("agent", 9, 12, "Of course")])

    def test_analysis_keys(self):
        self.assertEqual(set(self.r), self.TOP)
        self.assertEqual(set(self.r["words_per_minute"]), self.WPM)
        self.assertEqual(set(self.r["silence_analysis"]), self.SILENCE)
        self.assertEqual(set(self.r["interruption_analysis"]), self.INTR)
        self.assertEqual(set(self.r["response_time_analysis"]), self.RESP)
        self.assertEqual(set(self.r["question_analysis"]), self.QUEST)
        self.assertEqual(set(self.r["active_listening"]), self.LISTEN)

    def test_summary_keys(self):
        s = summarize_behavior(self.r)
        self.assertEqual(set(s), self.SUMMARY)

    def test_empty_input(self):
        r = analyze_behavior([])
        self.assertEqual((r["behavioral_score"], r["overall_assessment"]), (0.0, "unknown"))
        self.assertEqual(summarize_behavior(r)["summary"], "No behavioral data available.")

    def test_speaker_labels_use_reference_capitalisation(self):
        r = analyze_behavior([T("agent", 0, 2), T("customer", 4, 6)])
        self.assertEqual(r["silence_analysis"]["silences"][0]["after_speaker"], "Agent")


class MetricTests(SimpleTestCase):
    def test_wpm_and_pacing(self):
        r = analyze_behavior([T("agent", 0, 12, words(30)), T("customer", 13, 25, words(10))])["words_per_minute"]
        self.assertEqual(r["agent_wpm"], 150.0)
        self.assertEqual(r["agent_pacing"], "optimal")
        self.assertEqual(r["talk_ratio"], 3.0)

    def test_pacing_boundaries(self):
        self.assertEqual([B._pacing(x) for x in (0, 119.9, 120, 180, 180.1, 220, 220.1)],
                         ["unknown", "too_slow", "optimal", "optimal", "slightly_fast", "slightly_fast", "too_fast"])

    def test_silence_threshold_is_inclusive_at_half_second(self):
        found = analyze_behavior([T("agent", 0, 2), T("customer", 2.5, 4), T("agent", 4.49, 6)])["silence_analysis"]
        self.assertEqual(found["silence_count"], 1)  # 0.5 يُحتسب، 0.49 لا
        self.assertEqual(found["silences"][0]["duration"], 0.5)

    def test_interruption_needs_overlap_above_threshold_and_different_speakers(self):
        def count(overlap, second="customer"):
            return analyze_behavior([T("agent", 0, 5), T(second, 5 - overlap, 8)])["interruption_analysis"]["interruption_count"]
        self.assertEqual(count(0.3), 0)  # العتبة صارمة (>)
        self.assertEqual(count(0.31), 1)
        self.assertEqual(count(2.0, second="agent"), 0)  # المتحدث نفسه ليس مقاطعة

    def test_interruption_is_attributed_to_the_interrupter(self):
        r = analyze_behavior([T("customer", 0, 5, "my problem is"), T("agent", 3, 8, "let me stop you")])["interruption_analysis"]
        self.assertEqual((r["agent_interruptions"], r["customer_interruptions"]), (1, 0))
        self.assertEqual(r["interruptions"][0]["interrupted_speaker"], "Customer")

    def test_response_time_assessment(self):
        r = analyze_behavior([T("customer", 0, 3), T("agent", 4, 6), T("customer", 7, 9), T("agent", 10, 12)])["response_time_analysis"]
        self.assertEqual(r["avg_agent_response_time"], 1.0)
        self.assertEqual(r["agent_response_assessment"], "optimal")
        self.assertEqual([B._assess_response(x) for x in (0, 0.49, 0.5, 2.0, 2.1, 4.0, 4.1)],
                         ["unknown", "too_quick", "optimal", "optimal", "acceptable", "acceptable", "too_slow"])


class WordBoundaryFixTests(SimpleTestCase):
    """الأصل المرجعي يستعمل startswith/in على نص خام فيخطئ؛ هذه الاختبارات تثبّت الإصلاح."""

    def test_cancel_is_not_a_question(self):
        self.assertFalse(B._is_question("Cancel my account"))
        self.assertFalse(B._is_question("Issue with my bill"))
        self.assertFalse(B._is_question("Document received"))

    def test_real_questions_are_detected(self):
        for q in ("Can you hold on", "Is that correct", "What is your name", "That works?", "  how are you"):
            self.assertTrue(B._is_question(q), q)

    def test_listening_phrases_need_whole_words(self):
        def hits(text):
            return analyze_behavior([T("agent", 0, 3, text), T("customer", 4, 6)])["active_listening"]["acknowledgment_count"]
        self.assertEqual(hits("I will ensure it is fixed"), 0)  # "sure" داخل "ensure"
        self.assertEqual(hits("The sky is bright"), 0)  # "right" داخل "bright"
        self.assertEqual(hits("Absolutely, I understand"), 1)
        self.assertEqual(hits("Of course"), 1)


class ScoreTests(SimpleTestCase):
    def test_perfect_call_scores_100(self):
        # وكيل بسرعة 150 ك/د (30 كلمة في 12 ث)، سؤال في دور واحد من اثنين (0.5)، إصغاء في دور من اثنين، نسبة كلام 1.5.
        asks = "How can I help you today? " + words(24)
        listens = "Absolutely I understand " + words(27)
        turns = [T("agent", 0, 12, asks), T("customer", 13, 25, words(20)), T("agent", 26, 38, listens), T("customer", 39, 51, words(20))]
        r = analyze_behavior(turns)
        self.assertEqual(r["words_per_minute"]["agent_wpm"], 150.0)
        self.assertEqual(r["behavioral_score"], 100.0, r)
        self.assertEqual(r["overall_assessment"], "excellent")

    def test_agent_interruptions_cost_5_each_capped_at_20(self):
        def score(n):
            turns = []
            for i in range(n):
                s = i * 10
                turns += [T("customer", s, s + 5, words(10)), T("agent", s + 3, s + 8, "How can I help you? Of course")]
            return analyze_behavior(turns)["interruption_analysis"]["agent_interruptions"]
        self.assertEqual(score(2), 2)
        self.assertEqual(B._score({"agent_pacing": "optimal", "talk_ratio": 1, "agent_total_words": 10, "customer_total_words": 10},
                                  {"silence_percentage": 0}, {"agent_interruptions": 9}, {}, {"question_pattern": "good"},
                                  {"listening_assessment": "excellent"}), 80.0)

    def test_swapped_roles_guard(self):
        # "الوكيل" يتكلم 20% فقط من الكلمات (>50 كلمة إجمالًا): غالبًا الأدوار معكوسة → خصم 15
        w = {"agent_pacing": "optimal", "talk_ratio": 0.25, "agent_total_words": 20, "customer_total_words": 80}
        ok = {"agent_pacing": "optimal", "talk_ratio": 1.0, "agent_total_words": 50, "customer_total_words": 50}
        args = ({"silence_percentage": 0}, {"agent_interruptions": 0}, {}, {"question_pattern": "good"}, {"listening_assessment": "excellent"})
        self.assertEqual(B._score(ok, *args) - B._score(w, *args), 15.0)

    def test_assessment_boundaries(self):
        self.assertEqual([B.assess(x) for x in (100, 90, 89.9, 75, 74.9, 60, 59.9, 40, 39.9)],
                         ["excellent", "excellent", "good", "good", "acceptable", "acceptable", "needs_improvement", "needs_improvement", "poor"])

    def test_score_never_negative(self):
        bad = {"agent_pacing": "too_fast", "talk_ratio": 5, "agent_total_words": 10, "customer_total_words": 90}
        r = B._score(bad, {"silence_percentage": 50}, {"agent_interruptions": 99}, {"agent_response_assessment": "too_slow"},
                     {"question_pattern": "needs_improvement"}, {"listening_assessment": "needs_improvement"})
        self.assertGreaterEqual(r, 0.0)


class SummaryTests(SimpleTestCase):
    def test_issues_sorted_by_severity_and_strengths_listed(self):
        d = analyze_behavior([T("agent", 0, 4, words(40)), T("customer", 6, 20, words(5)), T("agent", 22, 26, words(30))])
        s = summarize_behavior(d)
        sev = [i["severity"] for i in s["key_issues"]]
        self.assertEqual(sev, sorted(sev, key={"high": 0, "medium": 1, "low": 2}.get))
        self.assertTrue(any(i["type"] == "active_listening" for i in s["key_issues"]))

    def test_narrative_starts_with_score(self):
        s = summarize_behavior(analyze_behavior([T("agent", 0, 4, "How can I help?"), T("customer", 5, 8, "hi")]))
        self.assertTrue(s["summary"].startswith("Overall behavioral score:"))


class GoldenSampleTests(SimpleTestCase):
    """التحليل على المرجع الذهبي (أدوار صحيحة 100%). يختبر المنطق منفصلًا عن أخطاء النماذج."""

    def analysis(self, name):
        truth = json.loads((SAMPLES / f"{name}.truth.json").read_text(encoding="utf-8"))
        return analyze_behavior([T(t["speaker"], t["start"], t["end"], t["text"]) for t in truth["turns"]])

    def test_angry_call_has_two_customer_interruptions(self):
        r = self.analysis("cancel_angry")["interruption_analysis"]
        self.assertEqual((r["customer_interruptions"], r["agent_interruptions"]), (2, 0))
        self.assertTrue(all(i["overlap_duration"] >= 0.6 for i in r["interruptions"]))

    def test_calls_without_overlap_have_no_interruptions(self):
        for name in ("billing_resolved", "quick_question"):
            self.assertEqual(self.analysis(name)["interruption_analysis"]["interruption_count"], 0, name)

    def test_cooperative_call_scores_higher_than_dismissive_one(self):
        self.assertGreater(self.analysis("billing_resolved")["behavioral_score"], self.analysis("cancel_angry")["behavioral_score"])


from ai.contract import SpeakerSegment


class SegmentInterruptionTests(SimpleTestCase):
    """أزمنة كلمات Whisper لا تتداخل؛ التداخل الحقيقي يأتي من مقاطع فصل المتحدثين."""

    TURNS = [Turn("S0", "agent", 0, 10, "let me explain the policy"), Turn("S1", "customer", 10.1, 16, "no I do not want that")]

    def run_with(self, *segs):
        return analyze_behavior(self.TURNS, [SpeakerSegment(*s) for s in segs])["interruption_analysis"]

    def test_turns_alone_miss_the_interruption(self):
        self.assertEqual(analyze_behavior(self.TURNS)["interruption_analysis"]["interruption_count"], 0)

    def test_overlapping_segments_reveal_customer_interrupting_agent(self):
        r = self.run_with((0, 10.4, "S0"), (9.9, 16, "S1"))  # S1 يبدأ والوكيل ما زال يتكلم 0.5 ث
        self.assertEqual((r["customer_interruptions"], r["agent_interruptions"]), (1, 0))
        self.assertEqual(r["interruptions"][0]["interrupted_speaker"], "Agent")
        self.assertIn("explain", r["interruptions"][0]["interrupted_text"])

    def test_overlap_below_threshold_is_ignored(self):
        self.assertEqual(self.run_with((0, 10.1, "S0"), (9.9, 16, "S1"))["interruption_count"], 0)  # 0.2 ث

    def test_same_speaker_segments_are_not_interruptions(self):
        self.assertEqual(self.run_with((0, 10, "S0"), (9, 12, "S0"))["interruption_count"], 0)

    def test_one_event_is_counted_once_even_if_seen_by_both_methods(self):
        turns = [Turn("S0", "agent", 0, 10.6, "talk"), Turn("S1", "customer", 10.0, 16, "interrupt")]  # تداخل 0.6 في النص
        r = analyze_behavior(turns, [SpeakerSegment(0, 10.6, "S0"), SpeakerSegment(10.0, 16, "S1")])["interruption_analysis"]
        self.assertEqual(r["interruption_count"], 1)

    def test_agent_interrupting_customer_is_attributed_correctly(self):
        r = self.run_with((0, 10, "S1"), (9.5, 16, "S0"))  # الأدوار: S0=agent، S1=customer
        self.assertEqual((r["agent_interruptions"], r["customer_interruptions"]), (1, 0))


import os
import unittest


@unittest.skipUnless(os.getenv("RUN_AI_TESTS") and os.getenv("HF_TOKEN"), "needs RUN_AI_TESTS=1 and HF_TOKEN (slow, loads models)")
class BehaviorEndToEndTests(SimpleTestCase):
    """الخط الحقيقي (Whisper + pyannote + أدوار + سلوك) مقابل المرجع الذهبي."""

    MAX_SCORE_GAP = 10  # الفرق الحالي الأقصى 10 (cancel_angry)؛ مصدره قياس السرعة: الأدوار الذهبية تشمل هوامش صمت

    def pipeline(self, name):
        from ai.diarization import assign_speakers, diarize, label_roles
        from ai.transcription import transcribe

        wav = str(SAMPLES / f"{name}.wav")
        segs = diarize(wav)
        return analyze_behavior(label_roles(assign_speakers(transcribe(wav), segs)), segs)

    def gold(self, name):
        truth = json.loads((SAMPLES / f"{name}.truth.json").read_text(encoding="utf-8"))
        return analyze_behavior([T(t["speaker"], t["start"], t["end"], t["text"]) for t in truth["turns"]])

    def test_pipeline_matches_gold_on_every_sample(self):
        for name in ("billing_resolved", "cancel_angry", "quick_question"):
            p, g = self.pipeline(name), self.gold(name)
            for key in ("agent_interruptions", "customer_interruptions"):
                self.assertEqual(p["interruption_analysis"][key], g["interruption_analysis"][key], f"{name}.{key}")
            self.assertLessEqual(abs(p["behavioral_score"] - g["behavioral_score"]), self.MAX_SCORE_GAP, name)
