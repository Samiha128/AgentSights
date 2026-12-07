import json
import os
import unittest
from pathlib import Path

from django.test import SimpleTestCase

from ai.metrics import wer

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


class WerTests(SimpleTestCase):
    def test_identical_is_zero(self):
        self.assertEqual(wer("Thank you for calling.", "thank you for calling"), 0.0)

    def test_one_substitution_in_four_words(self):
        self.assertEqual(wer("a b c d", "a b x d"), 0.25)

    def test_deletion_and_insertion_count(self):
        self.assertEqual(wer("a b c d", "a b d"), 0.25)
        self.assertEqual(wer("a b", "a b c"), 0.5)

    def test_empty_hypothesis_is_total_error(self):
        self.assertEqual(wer("hello world", ""), 1.0)

    def test_punctuation_and_case_are_ignored(self):
        self.assertEqual(wer("I'm sorry, sir!", "i'm sorry sir"), 0.0)


class SampleGroundTruthTests(SimpleTestCase):
    """العينات سليمة: أزمنة الأدوار متسلسلة، والتداخل مسموح فقط إذا أُعلن صراحة، والملف المدموج بطول المرجع."""

    def test_truth_files_are_consistent(self):
        files = sorted(SAMPLES.glob("*.truth.json"))
        self.assertGreaterEqual(len(files), 3)
        for f in files:
            truth = json.loads(f.read_text(encoding="utf-8"))
            prev_end = 0.0
            for t in truth["turns"]:
                if not t.get("overlaps_previous"):
                    self.assertGreaterEqual(t["start"], prev_end, f"{f.name}: undeclared overlap")
                self.assertGreater(t["end"], t["start"])
                prev_end = max(prev_end, t["end"])
            self.assertLessEqual(prev_end, truth["duration"])


@unittest.skipUnless(os.getenv("RUN_AI_TESTS"), "set RUN_AI_TESTS=1 to run model-based tests (slow, downloads models)")
class TranscriptionQualityTests(SimpleTestCase):
    MAX_WER = 0.15  # عتبة أولية؛ نشدّدها بعد أن نعرف الأداء الحقيقي

    def test_wer_is_acceptable_on_every_sample(self):
        from ai.transcription import transcribe

        for wav in sorted(SAMPLES.glob("*.wav")):
            truth = json.loads(wav.with_suffix(".truth.json").read_text(encoding="utf-8"))
            ref = " ".join(t["text"] for t in truth["turns"])
            result = transcribe(str(wav))
            self.assertEqual(result.language, "en")
            self.assertLessEqual(wer(ref, result.text), self.MAX_WER, wav.name)


from ai.contract import Segment, SpeakerSegment, Transcript, Turn, Word
from ai.diarization import assign_speakers, label_roles
from ai.metrics import role_accuracy


def _transcript(words):
    ws = [Word(s, e, t) for s, e, t in words]
    return Transcript("en", ws[-1].end, "test", [Segment(ws[0].start, ws[-1].end, " ".join(w.text for w in ws), ws)])


class AssignSpeakersTests(SimpleTestCase):
    SEGS = [SpeakerSegment(0, 3, "S0"), SpeakerSegment(3.2, 6, "S1")]

    def test_words_are_grouped_into_turns_by_speaker(self):
        tr = _transcript([(0.1, 0.4, "Thank"), (0.5, 0.8, "you"), (3.3, 3.6, "Hello"), (3.7, 4.0, "there")])
        turns = assign_speakers(tr, self.SEGS)
        self.assertEqual([(t.speaker, t.text) for t in turns], [("S0", "Thank you"), ("S1", "Hello there")])

    def test_word_straddling_boundary_goes_to_larger_overlap(self):
        tr = _transcript([(2.9, 3.5, "split")])  # 0.1s in S0, 0.3s in S1
        self.assertEqual(assign_speakers(tr, self.SEGS)[0].speaker, "S1")

    def test_word_in_silence_goes_to_nearest_segment(self):
        tr = _transcript([(3.10, 3.18, "um")])  # في الفجوة (3.0–3.2)، منتصفها 3.14 أقرب إلى S1
        self.assertEqual(assign_speakers(tr, self.SEGS)[0].speaker, "S1")

    def test_long_silence_splits_a_turn_of_the_same_speaker(self):
        tr = _transcript([(0.1, 0.4, "one"), (2.9, 3.0, "two")])
        turns = assign_speakers(tr, [SpeakerSegment(0, 3.1, "S0")], max_gap=2.0)
        self.assertEqual(len(turns), 2)

    def test_empty_inputs(self):
        self.assertEqual(assign_speakers(_transcript([(0, 1, "x")]), []), [])


class LabelRolesTests(SimpleTestCase):
    def turns(self, a_text, b_text):
        return [Turn("A", "unknown", 0, 1, a_text), Turn("B", "unknown", 1, 2, b_text)]

    def test_greeting_identifies_agent_regardless_of_who_speaks_first(self):
        t = label_roles(self.turns("I want to cancel my service", "Thank you for calling, how can I help"))
        self.assertEqual([x.role for x in t], ["customer", "agent"])

    def test_tie_falls_back_to_first_speaker_is_agent(self):
        t = label_roles(self.turns("hello", "hi"))
        self.assertEqual([x.role for x in t], ["agent", "customer"])

    def test_one_speaker_is_left_unknown(self):
        t = label_roles([Turn("A", "unknown", 0, 1, "thank you for calling")])
        self.assertEqual(t[0].role, "unknown")


class RoleAccuracyTests(SimpleTestCase):
    TRUTH = [{"speaker": "agent", "start": 0, "end": 2}, {"speaker": "customer", "start": 2, "end": 4}]

    def test_perfect(self):
        pred = [Turn("a", "agent", 0, 2, ""), Turn("b", "customer", 2, 4, "")]
        self.assertEqual(role_accuracy(self.TRUTH, pred)["accuracy"], 1.0)

    def test_swapped_roles_is_zero(self):
        pred = [Turn("a", "customer", 0, 2, ""), Turn("b", "agent", 2, 4, "")]
        self.assertEqual(role_accuracy(self.TRUTH, pred)["accuracy"], 0.0)

    def test_overlap_frames_are_excluded_not_counted_wrong(self):
        truth = self.TRUTH + [{"speaker": "customer", "start": 1.5, "end": 2.0}]
        pred = [Turn("a", "agent", 0, 1.5, ""), Turn("b", "customer", 2, 4, "")]
        r = role_accuracy(truth, pred)
        self.assertEqual(r["accuracy"], 1.0)
        self.assertGreater(r["overlap_frames_skipped"], 0)


@unittest.skipUnless(
    os.getenv("RUN_AI_TESTS") and os.getenv("HF_TOKEN"),
    "set RUN_AI_TESTS=1 and HF_TOKEN to run diarization quality tests (slow, downloads models)",
)
class DiarizationQualityTests(SimpleTestCase):
    MIN_ATTRIBUTION = 0.95  # عتبة تُشدَّد لاحقًا؛ المقاس الحالي ≥ 99.8% على العينات الاصطناعية

    def test_roles_are_attributed_correctly_on_every_sample(self):
        from ai.diarization import assign_speakers, diarize, label_roles
        from ai.transcription import transcribe

        for wav in sorted(SAMPLES.glob("*.wav")):
            truth = json.loads(wav.with_suffix(".truth.json").read_text(encoding="utf-8"))
            turns = label_roles(assign_speakers(transcribe(str(wav)), diarize(str(wav))))
            r = role_accuracy(truth["turns"], turns)
            self.assertEqual(len(turns), len(truth["turns"]), f"{wav.name}: wrong number of turns")
            self.assertGreaterEqual(r["attribution_accuracy"], self.MIN_ATTRIBUTION, wav.name)
