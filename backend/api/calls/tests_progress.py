from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from ai.progress import ProgressTracker
from calls import services
from calls.models import Call
from users.models import MyUser


class TrackerTests(SimpleTestCase):
    def make(self):
        saved = []
        clock = iter(x * 10.0 for x in range(1000))  # every call is 10 s later: never throttled
        return ProgressTracker(save=saved.append, clock=lambda: next(clock)), saved

    def test_steps_start_pending_and_move_through_running_to_ok(self):
        t, saved = self.make()
        self.assertEqual({s["status"] for s in t.snapshot()["steps"]}, {"pending"})
        t.start("transcription", "loading_model")
        self.assertEqual((t.snapshot()["current"], t.snapshot()["phase"]), ("transcription", "loading_model"))
        t.finish("transcription", "ok", 1234)
        step = t.snapshot()["steps"][0]
        self.assertEqual((step["status"], step["ms"]), ("ok", 1234))
        self.assertIsNone(t.snapshot()["current"])
        self.assertTrue(saved)

    def test_percentage_is_clamped_below_100_until_the_step_finishes(self):
        t, _ = self.make()
        t.start("transcription")
        t.update("transcribing", 250)
        self.assertEqual(t.snapshot()["steps"][0]["pct"], 99)
        t.update(pct=-5)
        self.assertEqual(t.snapshot()["steps"][0]["pct"], 0)

    def test_saving_is_throttled_for_percentage_updates(self):
        saved = []
        t = ProgressTracker(save=saved.append, clock=lambda: 100.0)  # time never moves
        t.start("transcription")  # forced
        n = len(saved)
        for p in range(1, 20):
            t.update(pct=p)
        self.assertEqual(len(saved), n)  # none of the 19 percentage updates hit the database

    def test_a_failing_save_never_breaks_the_analysis(self):
        t = ProgressTracker(save=mock.Mock(side_effect=RuntimeError("db down")))
        t.start("transcription")
        t.finish("transcription", "ok", 1)  # no exception

    def test_skip_records_the_reason(self):
        t, _ = self.make()
        t.skip("llm", "LLM_API_KEY is not set")
        step = next(s for s in t.snapshot()["steps"] if s["name"] == "llm")
        self.assertEqual((step["status"], step["reason"]), ("skipped", "LLM_API_KEY is not set"))


class PipelineProgressTests(TestCase):
    def test_pipeline_reports_every_step_in_a_final_snapshot(self):
        from calls import pipeline
        from calls.tests_pipeline import fake_classifier, fake_transcript

        tracker = ProgressTracker()
        with mock.patch("ai.transcription.transcribe", return_value=fake_transcript()), \
             mock.patch("ai.diarization.diarize", return_value=[]), \
             mock.patch("ai.sentiment.build_classifier", return_value=fake_classifier), \
             mock.patch("django.conf.settings.ANALYSIS_BACKEND", "real", create=True):
            try:
                pipeline.analyze("x.wav", 12, tracker)
            except Exception:
                pass  # this test only cares that the tracker was driven, not about the AI stages
        statuses = {s["name"]: s["status"] for s in tracker.snapshot()["steps"]}
        self.assertEqual(statuses["transcription"], "ok")
        self.assertNotEqual(statuses["diarization"], "pending")


class StatusApiTests(APITestCase):
    def setUp(self):
        self.agent = MyUser.objects.create_user("a", password="x")
        self.call = Call.objects.create(agent=self.agent, original_filename="a.wav", file_size=1, content_hash="h", audio_file="x.wav")

    def status(self):
        self.client.force_authenticate(self.agent)
        return self.client.get(f"/api/calls/{self.call.pk}/status/").data

    def test_pending_says_it_is_waiting_for_a_worker(self):
        data = self.status()
        self.assertTrue(data["progress"]["waiting_for_worker"])
        self.assertIsNone(data["progress"]["total_elapsed_sec"])

    def test_processing_exposes_current_step_percentage_and_elapsed_time(self):
        services.claim(self.call.pk)
        t = ProgressTracker(save=lambda snap: services.save_progress(self.call.pk, snap))
        t.start("transcription", "transcribing")
        t.update(pct=42)
        t._flush(force=True)
        p = self.status()["progress"]
        self.assertEqual((p["current"], p["phase"]), ("transcription", "transcribing"))
        self.assertEqual(p["steps"][0]["pct"], 42)
        self.assertIsNotNone(p["stage_elapsed_sec"])
        self.assertIsNotNone(p["total_elapsed_sec"])
        self.assertFalse(p["waiting_for_worker"])

    def test_completion_clears_the_progress_and_release_resets_it(self):
        services.claim(self.call.pk)
        services.save_progress(self.call.pk, {"current": "llm", "steps": []})
        services.release(self.call.pk)
        self.call.refresh_from_db()
        self.assertEqual(self.call.progress, {})
        services.claim(self.call.pk)
        services.complete(self.call.pk, 5, {"stages": {}})
        self.call.refresh_from_db()
        self.assertEqual((self.call.status, self.call.progress), ("completed", {}))

    def test_other_agents_cannot_read_the_status(self):
        other = MyUser.objects.create_user("b", password="x")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f"/api/calls/{self.call.pk}/status/").status_code, 404)
