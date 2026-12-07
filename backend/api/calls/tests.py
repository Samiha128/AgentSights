import io
import tempfile
import wave

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from users.models import MyUser

from .models import Call

TMP_MEDIA = tempfile.mkdtemp()


def make_wav(seconds=1, tone=0) -> bytes:
    """WAV s7i7 sghir. `tone` kaybdl l-contenu bach ykon hash mkhtlf."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes((b"\x00\x01" if tone else b"\x00\x00") * 8000 * seconds)
    return buf.getvalue()


def wav_upload(name="call.wav", tone=0):
    return SimpleUploadedFile(name, make_wav(tone=tone), content_type="audio/wav")


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class UploadTests(APITestCase):
    url = "/api/calls/upload/"

    def setUp(self):
        self.head = MyUser.objects.create_user("head", password="x", role=MyUser.Role.HEAD)
        self.agent = MyUser.objects.create_user("agent", password="x", reporting_to=self.head)
        self.other = MyUser.objects.create_user("other", password="x")
        self.client.force_authenticate(self.agent)

    def post(self, f):
        return self.client.post(self.url, {"audio_file": f}, format="multipart")

    def test_valid_upload_is_accepted_and_pending(self):
        r = self.post(wav_upload())
        self.assertEqual(r.status_code, 202, r.data)
        self.assertEqual(r.data["status"], "pending")
        call = Call.objects.get()
        self.assertEqual(call.agent, self.agent)
        self.assertEqual(call.original_filename, "call.wav")
        self.assertEqual(len(call.content_hash), 64)

    def test_stored_name_is_not_user_controlled(self):
        self.post(wav_upload("../../evil name.wav"))
        self.assertNotIn("evil", Call.objects.get().audio_file.name)

    def test_unauthenticated_rejected(self):
        self.client.force_authenticate(None)
        self.assertIn(self.post(wav_upload()).status_code, (401, 403))

    def test_only_agents_can_upload(self):
        self.client.force_authenticate(self.head)
        self.assertEqual(self.post(wav_upload()).status_code, 403)

    def test_wrong_extension_rejected(self):
        r = self.post(SimpleUploadedFile("notes.txt", b"hello"))
        self.assertEqual(r.status_code, 400)

    def test_fake_audio_content_rejected(self):
        r = self.post(SimpleUploadedFile("virus.wav", b"MZ\x90\x00 not audio at all"))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Call.objects.count(), 0)

    def test_empty_file_rejected(self):
        self.assertEqual(self.post(SimpleUploadedFile("a.wav", b"")).status_code, 400)

    @override_settings(MAX_AUDIO_UPLOAD_BYTES=1000)
    def test_too_large_rejected(self):
        self.assertEqual(self.post(wav_upload()).status_code, 400)

    def test_duplicate_returns_409_with_original_id(self):
        first = self.post(wav_upload())
        second = self.post(wav_upload(name="renamed.wav"))  # nfss l-contenu, smiya mkhtalfa
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.data["call_id"], first.data["id"])
        self.assertEqual(Call.objects.count(), 1)

    def test_same_file_by_different_agent_is_allowed(self):
        self.post(wav_upload())
        self.client.force_authenticate(self.other)
        self.assertEqual(self.post(wav_upload()).status_code, 202)

    def test_client_cannot_set_status(self):
        r = self.client.post(self.url, {"audio_file": wav_upload(), "status": "completed", "agent": self.other.id}, format="multipart")
        self.assertEqual(r.status_code, 202)
        call = Call.objects.get()
        self.assertEqual(call.status, "pending")
        self.assertEqual(call.agent, self.agent)


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class VisibilityTests(APITestCase):
    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.head1 = MyUser.objects.create_user("head1", password="x", role=MyUser.Role.HEAD)
        self.head2 = MyUser.objects.create_user("head2", password="x", role=MyUser.Role.HEAD)
        self.a1 = MyUser.objects.create_user("a1", password="x", reporting_to=self.head1)
        self.a2 = MyUser.objects.create_user("a2", password="x", reporting_to=self.head2)
        mk = lambda agent, h: Call.objects.create(agent=agent, audio_file="x.wav", original_filename="x.wav", file_size=1, content_hash=h)
        self.c1, self.c2 = mk(self.a1, "1" * 64), mk(self.a2, "2" * 64)

    def ids(self, user):
        self.client.force_authenticate(user)
        return {c["id"] for c in self.client.get("/api/calls/").data["results"]}

    def test_scopes_per_role(self):
        self.assertEqual(self.ids(self.a1), {self.c1.id})
        self.assertEqual(self.ids(self.head1), {self.c1.id})
        self.assertEqual(self.ids(self.head2), {self.c2.id})
        self.assertEqual(self.ids(self.admin), {self.c1.id, self.c2.id})

    def test_other_agents_call_is_404_not_403(self):
        self.client.force_authenticate(self.a1)
        self.assertEqual(self.client.get(f"/api/calls/{self.c2.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/calls/{self.c1.id}/").status_code, 200)

    def test_superuser_gets_admin_role(self):
        self.assertEqual(self.admin.role, "admin")

    def test_response_hides_internal_fields(self):
        self.client.force_authenticate(self.a1)
        data = self.client.get(f"/api/calls/{self.c1.id}/").data
        self.assertNotIn("content_hash", data)
        self.assertNotIn("audio_file", data)
