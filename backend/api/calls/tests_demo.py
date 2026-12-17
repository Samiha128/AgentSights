import io
import json
import tempfile
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from calls import demo
from calls.models import Call
from calls.validators import sha256_of
from users.models import MyUser

MP3 = b"ID3\x04\x00\x00\x00\x00\x00\x00" + b"\x00" * 200  # passes the magic-bytes check; never decoded in demo mode
RESULTS = {"schema_version": 1, "stages": {"scoring": {"status": "ok", "quality": {"score": 81}, "csat": {"score": 4.1}, "skills": {}}}}


def write_fixture(entries):
    path = Path(tempfile.mkdtemp()) / "demo_calls.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return path


def entry_for(blob, name="good.mp3"):
    return {"filename": name, "content_hash": sha256_of(SimpleUploadedFile(name, blob)), "duration_sec": 57, "results": RESULTS}


class DemoUploadTests(APITestCase):
    def setUp(self):
        self.agent = MyUser.objects.create_user("a", password="x")
        self.client.force_authenticate(self.agent)
        self.fixture = write_fixture([entry_for(MP3)])
        demo.load_fixture.cache_clear()
        self.addCleanup(demo.load_fixture.cache_clear)

    def upload(self, blob=MP3, name="good.mp3"):
        return self.client.post("/api/calls/upload/", {"audio_file": SimpleUploadedFile(name, blob, "audio/mpeg")}, format="multipart")

    def test_a_sample_call_is_completed_instantly_with_the_precomputed_results(self):
        with override_settings(DEMO_MODE=True), mock.patch.object(demo, "FIXTURE", self.fixture), \
             mock.patch("calls.views.enqueue_analysis") as enqueue:
            demo.load_fixture.cache_clear()
            r = self.upload()
            self.assertEqual(r.status_code, 202, r.data)
            enqueue.assert_not_called()  # no worker is needed
            call = Call.objects.get()
            self.assertEqual((call.status, call.duration_sec, call.audio_file.name), ("completed", 57, ""))
            self.assertEqual(r.data["score"], 81)

    def test_uploading_the_same_sample_twice_is_a_duplicate_not_a_second_call(self):
        with override_settings(DEMO_MODE=True), mock.patch.object(demo, "FIXTURE", self.fixture):
            demo.load_fixture.cache_clear()
            self.assertEqual(self.upload().status_code, 202)
            r = self.upload()
            self.assertEqual((r.status_code, r.data["call_id"]), (409, Call.objects.get().id))

    def test_any_other_file_is_refused_in_demo_mode(self):
        with override_settings(DEMO_MODE=True), mock.patch.object(demo, "FIXTURE", self.fixture), \
             mock.patch("calls.views.enqueue_analysis") as enqueue:
            demo.load_fixture.cache_clear()
            r = self.upload(MP3 + b"other bytes", "mine.mp3")
            self.assertEqual(r.status_code, 400)
            self.assertIn("Demo mode", r.data["error"])
            self.assertFalse(Call.objects.exists())
            enqueue.assert_not_called()

    def test_without_demo_mode_the_normal_queue_is_used(self):
        with override_settings(DEMO_MODE=False, MEDIA_ROOT=tempfile.mkdtemp()), mock.patch("calls.views.enqueue_analysis"), \
             mock.patch("django.db.transaction.on_commit", lambda f: None):
            r = self.upload()
            self.assertEqual(r.status_code, 202)
            self.assertEqual(Call.objects.get().status, "pending")


class ExportAndSeedTests(TestCase):
    def test_export_then_seed_builds_a_usable_demo(self):
        owner = MyUser.objects.create_user("local", password="x")
        for n in range(4):
            Call.objects.create(agent=owner, audio_file=f"x{n}", original_filename=f"s{n}.mp3", file_size=1, content_hash=f"{n:064d}",
                                status=Call.Status.COMPLETED, duration_sec=30 + n, results=RESULTS)
        out = Path(tempfile.mkdtemp())
        with override_settings(BASE_DIR=out):
            call_command("export_demo", "local", stdout=io.StringIO())
            exported = json.loads((out / "demo" / "demo_calls.json").read_text())
        self.assertEqual(len(exported), 4)

        fixture = write_fixture(exported)
        with mock.patch.object(demo, "FIXTURE", fixture):
            demo.load_fixture.cache_clear()
            call_command("seed_demo", stdout=io.StringIO())
            call_command("seed_demo", stdout=io.StringIO())  # second run: nothing duplicated
        demo.load_fixture.cache_clear()
        self.assertEqual(set(MyUser.objects.exclude(username="local").values_list("username", flat=True)),
                         {"demo_admin", "demo_head", "demo_agent", "demo_agent2"})
        self.assertEqual(Call.objects.filter(agent__username__startswith="demo_").count(), 3)  # last 2 sample calls stay free on demo_agent
        self.assertTrue(MyUser.objects.get(username="demo_agent").check_password("demo-AgentSights-2026"))
        self.assertEqual(MyUser.objects.get(username="demo_agent").reporting_to.username, "demo_head")
