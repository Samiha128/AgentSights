import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from django.core.files import File
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from ai.contract import Segment, SpeakerSegment, Transcript, Word
from ai.diarization import DiarizationUnavailable
from users.models import MyUser

from . import pipeline, tasks
from .models import Call

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
TMP = tempfile.mkdtemp()


def fake_transcript():
    """وكيل ثم زبون، بكلمات وأزمنة، دون أي نموذج."""
    def seg(start, words):
        ws, t = [], start
        for w in words.split():
            ws.append(Word(t, t + 0.3, w)); t += 0.35
        return Segment(start, t, words, ws)
    return Transcript("en", 12.0, "fake", [
        seg(0.0, "Thank you for calling how can I help you today"),
        seg(6.0, "I want to cancel my service"),
    ])


SEGS = [SpeakerSegment(0.0, 5.0, "SPEAKER_00"), SpeakerSegment(6.0, 9.0, "SPEAKER_01")]


def fake_classifier(texts):
    """Model mzyf: "cancel" = negative. Tests ma kat7mlch model l7a9i9i (500MB + torch)."""
    return [{"label": "negative" if "cancel" in t.lower() else "neutral", "score": 0.9} for t in texts]


@mock.patch.dict(os.environ, {"LLM_API_KEY": ""})  # a key in the developer's .env must never make tests call the real API
@override_settings(ANALYSIS_BACKEND="full")
class PipelineStageTests(TestCase):
    def run_pipeline(self, transcript=None, diarize=None):
        with mock.patch("ai.transcription.transcribe", return_value=transcript or fake_transcript()) as t, \
             mock.patch("ai.sentiment._load", return_value=fake_classifier), \
             mock.patch("ai.diarization.diarize", **({"return_value": SEGS} if diarize is None else diarize)) as d:
            return pipeline.analyze("x.wav", 12), t, d

    def test_full_run_produces_roles_and_behavior(self):
        res, _, _ = self.run_pipeline()
        self.assertEqual(res["schema_version"], 1)
        self.assertEqual({k: v["status"] for k, v in res["stages"].items()},
                         {"transcription": "ok", "diarization": "ok", "behavioral": "ok", "sentiment": "ok", "llm": "skipped", "scoring": "ok"})
        self.assertEqual([t["role"] for t in res["transcript"]["turns"]], ["agent", "customer"])
        self.assertIn("behavioral_score", res["stages"]["behavioral"]["analysis"])
        self.assertIn("key_issues", res["stages"]["behavioral"]["summary"])

    def test_every_stage_records_its_duration(self):
        res, _, _ = self.run_pipeline()
        for name in ("transcription", "diarization", "behavioral", "sentiment"):
            self.assertIsInstance(res["stages"][name]["ms"], int)

    def test_diarization_unavailable_keeps_the_transcript(self):
        res, _, _ = self.run_pipeline(diarize={"side_effect": DiarizationUnavailable("HF_TOKEN is not set.")})
        self.assertEqual(res["stages"]["diarization"]["status"], "failed")
        self.assertEqual(res["stages"]["diarization"]["error"], "HF_TOKEN is not set.")
        self.assertEqual(res["stages"]["behavioral"]["status"], "skipped")
        turns = res["transcript"]["turns"]
        self.assertEqual(len(turns), 2)  # النص محفوظ
        self.assertEqual({t["role"] for t in turns}, {"unknown"})

    def test_unexpected_diarization_error_does_not_leak_details(self):
        res, _, _ = self.run_pipeline(diarize={"side_effect": RuntimeError("C:\\secret\\path token=hf_abc")})
        self.assertEqual(res["stages"]["diarization"]["error"], "Stage failed unexpectedly.")
        self.assertNotIn("secret", str(res))

    def test_behavior_failure_is_isolated(self):
        with mock.patch("ai.behavior.analyze_behavior", side_effect=ValueError("bug")):
            res, _, _ = self.run_pipeline()
        self.assertEqual(res["stages"]["behavioral"]["status"], "failed")
        self.assertEqual(res["stages"]["diarization"]["status"], "ok")
        self.assertEqual(len(res["transcript"]["turns"]), 2)

    def test_sentiment_result_is_in_the_stage(self):
        res, _, _ = self.run_pipeline()
        stage = res["stages"]["sentiment"]
        self.assertEqual([t["label"] for t in stage["turns"]], ["neutral", "negative"])
        self.assertEqual(stage["summary"]["overall"], "negative")

    def test_sentiment_failure_is_isolated(self):
        """Model tay7 (ma t7mlch...) = call kamla b transcript w behavioral, w stage kayban failed."""
        with mock.patch("ai.sentiment.analyze_sentiment", side_effect=RuntimeError("C:\\secret\\model")):
            res, _, _ = self.run_pipeline()
        self.assertEqual(res["stages"]["sentiment"]["status"], "failed")
        self.assertEqual(res["stages"]["sentiment"]["error"], "Stage failed unexpectedly.")
        self.assertEqual(res["stages"]["behavioral"]["status"], "ok")
        self.assertNotIn("secret", str(res))

    def test_sentiment_skipped_without_roles(self):
        res, _, _ = self.run_pipeline(diarize={"side_effect": DiarizationUnavailable("HF_TOKEN is not set.")})
        self.assertEqual(res["stages"]["sentiment"]["status"], "skipped")

    def test_silent_audio_skips_later_stages_without_error(self):
        empty = Transcript("en", 5.0, "fake", [])
        res, _, d = self.run_pipeline(transcript=empty)
        d.assert_not_called()  # لا نكلّف نموذجًا ثقيلًا على صمت
        self.assertEqual(res["stages"]["diarization"]["status"], "skipped")
        self.assertEqual(res["stages"]["behavioral"]["status"], "skipped")
        self.assertEqual(res["transcript"]["turns"], [])

    def test_transcription_failure_propagates(self):
        with mock.patch("ai.transcription.transcribe", side_effect=RuntimeError("model crashed")):
            with self.assertRaises(RuntimeError):
                pipeline.analyze("x.wav", 12)

    def test_results_are_json_serialisable(self):
        import json
        res, _, _ = self.run_pipeline()
        json.dumps(res)


@mock.patch.dict(os.environ, {"LLM_API_KEY": "test-key-not-real"})
@override_settings(ANALYSIS_BACKEND="full")
class LlmStageTests(TestCase):
    """Same pipeline, but with an LLM key present. The LLM itself is replaced by a fake: no network."""

    def run_pipeline(self, diarize=None):
        with mock.patch("ai.transcription.transcribe", return_value=fake_transcript()) as t, \
             mock.patch("ai.sentiment._load", return_value=fake_classifier), \
             mock.patch("ai.diarization.diarize", **({"return_value": SEGS} if diarize is None else diarize)) as d:
            return pipeline.analyze("x.wav", 12), t, d

    FAKE = {"analysis": {"intent": "cancellation"}, "cache": "miss", "usage": {"calls": 1}}

    def test_stage_runs_when_a_key_is_present(self):
        with mock.patch("ai.llm_analysis.analyze_cached", return_value=self.FAKE) as m:
            res, _, _ = self.run_pipeline()
        self.assertEqual(res["stages"]["llm"]["status"], "ok")
        self.assertEqual(res["stages"]["llm"]["analysis"]["intent"], "cancellation")
        m.assert_called_once()

    def test_scoring_stage_combines_the_stages(self):
        fake = {**self.FAKE, "analysis": {"intent": "cancellation", "resolution": "unresolved",
                                          "rubric": [{"criterion": "empathy", "score": 2, "evidence": "x y z"}]}}
        with mock.patch("ai.llm_analysis.analyze_cached", return_value=fake):
            res, _, _ = self.run_pipeline()
        scoring = res["stages"]["scoring"]
        self.assertEqual(scoring["status"], "ok")
        self.assertEqual(scoring["skills"], {"Empathy": 40})
        self.assertTrue(scoring["sources"]["llm"])
        self.assertLessEqual(scoring["csat"]["score"], 3.0)  # unresolved + weak empathy

    def test_llm_failure_is_isolated_and_message_is_safe(self):
        from ai.llm_client import LLMError
        with mock.patch("ai.llm_analysis.analyze_cached", side_effect=LLMError("LLM call failed after 4 attempts (last: HTTP 429).")):
            res, _, _ = self.run_pipeline()
        self.assertEqual(res["stages"]["llm"]["status"], "failed")
        self.assertIn("429", res["stages"]["llm"]["error"])
        self.assertEqual(res["stages"]["sentiment"]["status"], "ok")  # the other stages are untouched

    def test_unexpected_llm_error_does_not_leak(self):
        with mock.patch("ai.llm_analysis.analyze_cached", side_effect=RuntimeError("secret_internal_detail")):
            res, _, _ = self.run_pipeline()
        self.assertEqual(res["stages"]["llm"]["error"], "Stage failed unexpectedly.")

    def test_without_roles_the_llm_is_not_called(self):
        with mock.patch("ai.llm_analysis.analyze_cached") as m:
            res, _, _ = self.run_pipeline(diarize={"side_effect": DiarizationUnavailable("x")})
        m.assert_not_called()
        self.assertEqual(res["stages"]["llm"]["status"], "skipped")


@mock.patch.dict(os.environ, {"LLM_API_KEY": ""})
@override_settings(MEDIA_ROOT=TMP, ANALYSIS_BACKEND="full")
class TaskIntegrationTests(TestCase):
    """المهمة كاملة (ffprobe الحقيقي) مع نماذج مُحاكاة: الحالة والنتائج تُكتبان في قاعدة البيانات."""

    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="x")
        self.call = Call(agent=self.agent, original_filename="q.wav", file_size=1, content_hash="a" * 64)
        with open(SAMPLES / "quick_question.wav", "rb") as f:
            self.call.audio_file.save("q.wav", File(f), save=False)
        self.call.save()

    def test_completed_call_stores_results(self):
        with mock.patch("ai.transcription.transcribe", return_value=fake_transcript()), \
             mock.patch("ai.diarization.diarize", return_value=SEGS):
            self.assertEqual(tasks.analyze_call_task.apply(args=[self.call.id]).get(), "completed")
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, "completed")
        self.assertEqual(self.call.results["stages"]["behavioral"]["status"], "ok")
        self.assertGreater(self.call.duration_sec, 0)

    def test_transcription_crash_fails_the_call_with_a_generic_message(self):
        with mock.patch("ai.transcription.transcribe", side_effect=RuntimeError("CUDA oom at /secret")):
            self.assertEqual(tasks.analyze_call_task.apply(args=[self.call.id]).get(), "failed")
        self.call.refresh_from_db()
        self.assertEqual(self.call.status, "failed")
        self.assertNotIn("secret", self.call.error_message)


@override_settings(MEDIA_ROOT=TMP)
class ResultsApiTests(APITestCase):
    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="x")
        self.call = Call.objects.create(agent=self.agent, audio_file="x.wav", original_filename="x.wav", file_size=1,
                                        content_hash="b" * 64, status="completed", results={"schema_version": 1, "stages": {}})
        self.client.force_authenticate(self.agent)

    def test_detail_includes_results_but_list_does_not(self):
        self.assertEqual(self.client.get(f"/api/calls/{self.call.id}/").data["results"]["schema_version"], 1)
        self.assertNotIn("results", self.client.get("/api/calls/").data["results"][0])


@unittest.skipUnless(os.getenv("RUN_AI_TESTS") and os.getenv("HF_TOKEN"), "needs RUN_AI_TESTS=1 and HF_TOKEN (slow, loads models)")
@mock.patch.dict(os.environ, {"LLM_API_KEY": ""})
@override_settings(MEDIA_ROOT=TMP, ANALYSIS_BACKEND="full")
class RealEndToEndTests(TestCase):
    """ملف صوتي حقيقي → المهمة → قاعدة البيانات، بالنماذج الحقيقية بلا أي محاكاة."""

    def run_sample(self, name):
        agent = MyUser.objects.create_user(f"agent_{name}", password="x")
        call = Call(agent=agent, original_filename=f"{name}.wav", file_size=1, content_hash=name.ljust(64, "0"))
        with open(SAMPLES / f"{name}.wav", "rb") as f:
            call.audio_file.save(f"{name}.wav", File(f), save=False)
        call.save()
        self.assertEqual(tasks.analyze_call_task.apply(args=[call.id]).get(), "completed")
        call.refresh_from_db()
        return call

    def test_angry_call_end_to_end(self):
        call = self.run_sample("cancel_angry")
        stages = call.results["stages"]
        self.assertEqual({k: v["status"] for k, v in stages.items()}, {"transcription": "ok", "diarization": "ok", "behavioral": "ok", "sentiment": "ok", "llm": "skipped", "scoring": "ok"})
        intr = stages["behavioral"]["analysis"]["interruption_analysis"]
        self.assertEqual((intr["customer_interruptions"], intr["agent_interruptions"]), (2, 0))
        roles = [t["role"] for t in call.results["transcript"]["turns"]]
        self.assertEqual(set(roles), {"agent", "customer"})
        self.assertTrue(call.results["transcript"]["turns"][0]["text"].lower().startswith("thank you for calling"))
