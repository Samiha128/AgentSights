import os
import tempfile
from datetime import timedelta
from unittest import mock

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from users.models import MyUser

from . import services, tasks
from .models import Call
from .tests import make_wav, wav_upload

TMP = tempfile.mkdtemp()


def make_call(agent, name="a.wav", data=None, **kw):
    """سجل فعلي بملف حقيقي على القرص."""
    n = Call.objects.count()
    call = Call(agent=agent, original_filename=name, file_size=1, content_hash=f"{n:064d}", **kw)
    call.audio_file.save(name, ContentFile(data if data is not None else make_wav()), save=False)
    call.save()
    return call


@override_settings(MEDIA_ROOT=TMP, FAKE_ANALYSIS_SECONDS=0, ANALYSIS_BACKEND="stub")
class WorkerTests(TestCase):
    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="x")

    def run_task(self, call):
        return tasks.analyze_call_task.apply(args=[call.id]).get()

    def test_happy_path_completes_with_duration(self):
        call = make_call(self.agent)
        self.assertEqual(self.run_task(call), "completed")
        call.refresh_from_db()
        self.assertEqual(call.status, "completed")
        self.assertEqual(call.attempts, 1)
        self.assertEqual(call.duration_sec, 1)
        self.assertIsNotNone(call.finished_at)

    def test_fake_audio_with_valid_header_fails_permanently_without_retry(self):
        data = b"RIFF" + b"\x00" * 4 + b"WAVE" + b"garbage" * 50  # يمر من magic bytes، ويسقط عند فك الترميز
        call = make_call(self.agent, data=data)
        with mock.patch.object(tasks.analyze_call_task, "apply_async") as retry:
            self.assertEqual(self.run_task(call), "failed")
        retry.assert_not_called()
        call.refresh_from_db()
        self.assertEqual(call.status, "failed")
        self.assertIn("decoded", call.error_message)

    def test_second_delivery_of_same_message_is_ignored(self):
        call = make_call(self.agent)
        self.assertEqual(self.run_task(call), "completed")
        self.assertEqual(self.run_task(call), "skipped")  # إعادة تسليم أو sweeper
        call.refresh_from_db()
        self.assertEqual(call.attempts, 1)

    def test_only_one_of_two_claims_wins(self):
        call = make_call(self.agent)
        self.assertIsNotNone(services.claim(call.id))
        self.assertIsNone(services.claim(call.id))

    def test_transient_error_releases_and_reschedules_with_backoff(self):
        call = make_call(self.agent)
        with mock.patch("calls.tasks.pipeline.probe_audio", side_effect=services.TransientError("net")), \
             mock.patch.object(tasks.analyze_call_task, "apply_async") as again:
            self.assertEqual(self.run_task(call), "retry")
        call.refresh_from_db()
        self.assertEqual(call.status, "pending")
        again.assert_called_once()
        self.assertEqual(again.call_args.kwargs["countdown"], 30)

    @override_settings(CALL_MAX_ATTEMPTS=2)
    def test_transient_error_gives_up_at_max_attempts(self):
        call = make_call(self.agent, attempts=1)
        with mock.patch("calls.tasks.pipeline.probe_audio", side_effect=services.TransientError("net")):
            self.assertEqual(self.run_task(call), "failed")
        call.refresh_from_db()
        self.assertEqual(call.status, "failed")

    @override_settings(CALL_MAX_ATTEMPTS=3)
    def test_poison_message_is_not_processed_again(self):
        call = make_call(self.agent, attempts=3)  # قتل العامل 3 مرات
        with mock.patch("calls.tasks.pipeline.probe_audio") as probe:
            self.assertEqual(self.run_task(call), "poisoned")
        probe.assert_not_called()
        call.refresh_from_db()
        self.assertEqual(call.status, "failed")

    def test_unexpected_bug_hides_internals_from_user(self):
        call = make_call(self.agent)
        with mock.patch("calls.tasks.pipeline.analyze", side_effect=KeyError("secret_internal_detail")):
            self.assertEqual(self.run_task(call), "failed")
        call.refresh_from_db()
        self.assertNotIn("secret_internal_detail", call.error_message)

    def test_completed_call_cannot_be_failed_afterwards(self):
        call = make_call(self.agent)
        self.run_task(call)
        self.assertFalse(services.fail(call.id, "late failure"))
        call.refresh_from_db()
        self.assertEqual(call.status, "completed")


@override_settings(MEDIA_ROOT=TMP, CALL_STUCK_AFTER_MINUTES=35, CALL_REQUEUE_AFTER_MINUTES=10, CALL_MAX_ATTEMPTS=3)
class SweeperTests(TestCase):
    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="x")

    def age(self, call, minutes, field="started_at"):
        # update() يتجاوز auto_now، وهو المطلوب لمحاكاة سجل قديم.
        Call.objects.filter(pk=call.pk).update(**{field: timezone.now() - timedelta(minutes=minutes)})

    def test_stuck_call_goes_back_to_queue(self):
        call = make_call(self.agent, status="processing", attempts=1)
        self.age(call, 40)
        with mock.patch.object(tasks.analyze_call_task, "apply_async") as q:
            self.assertEqual(tasks.recover_stuck_calls(), 1)
        call.refresh_from_db()
        self.assertEqual(call.status, "pending")
        q.assert_called_once()

    def test_stuck_call_at_max_attempts_fails(self):
        call = make_call(self.agent, status="processing", attempts=3)
        self.age(call, 40)
        tasks.recover_stuck_calls()
        call.refresh_from_db()
        self.assertEqual(call.status, "failed")

    def test_recent_processing_call_is_left_alone(self):
        call = make_call(self.agent, status="processing", attempts=1)
        self.age(call, 5)
        self.assertEqual(tasks.recover_stuck_calls(), 0)

    def test_old_pending_is_requeued_and_touched(self):
        call = make_call(self.agent)
        self.age(call, 30, "updated_at")
        with mock.patch.object(tasks.analyze_call_task, "apply_async") as q:
            self.assertEqual(tasks.requeue_pending_calls(), 1)
            q.assert_called_once()
            # بعد اللمس لا يُعاد إرساله مباشرة
            self.assertEqual(tasks.requeue_pending_calls(), 0)

    def test_fresh_pending_is_not_requeued(self):
        make_call(self.agent)
        self.assertEqual(tasks.requeue_pending_calls(), 0)

    @override_settings(ORPHAN_FILE_MIN_AGE_MINUTES=60)
    def test_orphan_cleanup_removes_only_old_unreferenced_files(self):
        kept = make_call(self.agent)
        old_orphan = os.path.join(TMP, "call_recordings", "orphan_old.wav")
        young_orphan = os.path.join(TMP, "call_recordings", "orphan_young.wav")
        os.makedirs(os.path.dirname(old_orphan), exist_ok=True)
        for p in (old_orphan, young_orphan):
            open(p, "wb").write(b"x")
        two_hours_ago = timezone.now().timestamp() - 7200
        os.utime(old_orphan, (two_hours_ago, two_hours_ago))
        os.utime(kept.audio_file.path, (two_hours_ago, two_hours_ago))  # قديم لكن مرتبط بسجل

        self.assertEqual(tasks.cleanup_orphan_files(), 1)
        self.assertFalse(os.path.exists(old_orphan))
        self.assertTrue(os.path.exists(young_orphan))
        self.assertTrue(os.path.exists(kept.audio_file.path))


@override_settings(MEDIA_ROOT=TMP)
class UploadQueueTests(APITestCase):
    url = "/api/calls/upload/"

    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="x")
        self.client.force_authenticate(self.agent)

    def post(self, f):
        return self.client.post(self.url, {"audio_file": f}, format="multipart")

    def test_task_is_enqueued_only_after_commit(self):
        with mock.patch.object(tasks.analyze_call_task, "apply_async") as q:
            with self.captureOnCommitCallbacks(execute=False) as cbs:
                r = self.post(wav_upload(tone=1))
                q.assert_not_called()  # قبل الـ commit لا شيء
            self.assertEqual(len(cbs), 1)
            cbs[0]()
            q.assert_called_once_with(args=[r.data["id"]], countdown=0)

    def test_broker_down_still_accepts_upload_and_keeps_it_pending(self):
        with mock.patch.object(tasks.analyze_call_task, "apply_async", side_effect=ConnectionError("redis down")):
            with self.captureOnCommitCallbacks(execute=True):
                r = self.post(wav_upload(tone=1))
        self.assertEqual(r.status_code, 202)
        self.assertEqual(Call.objects.get().status, "pending")  # sweeper سيلتقطه

    @override_settings(MAX_ACTIVE_CALLS_PER_AGENT=2)
    def test_quota_blocks_flooding_agent_but_not_others(self):
        make_call(self.agent, status="pending")
        make_call(self.agent, status="processing")
        r = self.post(wav_upload(tone=1))
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r["Retry-After"], "60")
        other = MyUser.objects.create_user("other", password="x")
        self.client.force_authenticate(other)
        self.assertEqual(self.post(wav_upload(tone=1)).status_code, 202)

    def test_finished_calls_do_not_count_against_quota(self):
        with override_settings(MAX_ACTIVE_CALLS_PER_AGENT=1):
            make_call(self.agent, status="completed")
            self.assertEqual(self.post(wav_upload(tone=1)).status_code, 202)

    def test_race_duplicate_leaves_no_orphan_file(self):
        first = self.post(wav_upload(tone=1))
        self.assertEqual(first.status_code, 202)
        folder = os.path.join(TMP, "call_recordings")
        count = lambda: sum(len(f) for _, _, f in os.walk(folder))
        before = count()
        # نحاكي السباق: الفحص المسبق لا يرى السجل، فيقع الـ IntegrityError عند الحفظ.
        with mock.patch("calls.views.UploadCallView._find_existing", return_value=None):
            r = self.post(wav_upload(tone=1))
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.data["call_id"], first.data["id"])
        self.assertEqual(count(), before)  # الملف المكرر حُذف
