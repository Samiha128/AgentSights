import tempfile

from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from users.models import MyUser

from .models import Call

TMP = tempfile.mkdtemp()
RESULTS = {"schema_version": 1, "stages": {
    "sentiment": {"summary": {"overall": "negative"}},
    "behavioral": {"analysis": {"behavioral_score": 71.0}},
    "llm": {"analysis": {"summary": "Customer was charged twice."}},
    "scoring": {"quality": {"score": 68.5}, "csat": {"score": 2.4}},
}}


def make_call(agent, n, status=Call.Status.COMPLETED, results=None):
    return Call.objects.create(agent=agent, audio_file=f"x{n}.wav", original_filename=f"x{n}.wav", file_size=1,
                               content_hash=f"{n:064d}", status=status, results=results, finished_at=timezone.now())


@override_settings(MEDIA_ROOT=TMP)
class CallApiExtrasTests(APITestCase):
    def setUp(self):
        self.head = MyUser.objects.create_user("head", password="x", role=MyUser.Role.HEAD, first_name="Jo", last_name="Lee")
        self.agent = MyUser.objects.create_user("agent", password="x", reporting_to=self.head)
        self.other = MyUser.objects.create_user("other", password="x")
        self.mine = make_call(self.agent, 1, results=RESULTS)
        self.theirs = make_call(self.other, 2, results=RESULTS)

    def test_call_payload_carries_the_numbers_the_dashboard_shows(self):
        self.client.force_authenticate(self.agent)
        data = self.client.get(f"/api/calls/{self.mine.id}/").data
        self.assertEqual((data["sentiment"], data["score"], data["behavioral_score"], data["estimated_csat"]), ("negative", 68.5, 71.0, 2.4))
        self.assertEqual(data["summary"], "Customer was charged twice.")
        self.assertEqual(data["agent_name"], "agent")  # falls back to the username when there is no real name

    def test_call_without_results_gives_nulls_not_errors(self):
        pending = make_call(self.agent, 3, status=Call.Status.PENDING)
        self.client.force_authenticate(self.agent)
        data = self.client.get(f"/api/calls/{pending.id}/").data
        self.assertEqual([data[k] for k in ("sentiment", "score", "estimated_csat", "summary")], [None] * 4)

    def test_list_stays_light_and_has_no_raw_results(self):
        self.client.force_authenticate(self.agent)
        row = self.client.get("/api/calls/").data["results"][0]
        self.assertNotIn("results", row)
        self.assertNotIn("audio_file", row)

    def test_my_calls_is_only_my_own_even_for_a_head(self):
        make_call(self.head, 9)
        self.client.force_authenticate(self.head)
        ids = [c["id"] for c in self.client.get("/api/calls/my-calls/").data["results"]]
        self.assertEqual(len(ids), 1)
        self.assertNotIn(self.mine.id, ids)  # /api/calls/ would show the agent's call to the head, my-calls must not

    def test_status_endpoint_is_tiny_and_respects_visibility(self):
        self.client.force_authenticate(self.agent)
        self.assertEqual(set(self.client.get(f"/api/calls/{self.mine.id}/status/").data), {"id", "status", "error_message", "updated_at", "progress"})
        self.assertEqual(self.client.get(f"/api/calls/{self.theirs.id}/status/").status_code, 404)

    def test_queue_status_counts_only_what_the_user_may_see(self):
        make_call(self.agent, 4, status=Call.Status.PENDING)
        make_call(self.agent, 5, status=Call.Status.PROCESSING)
        make_call(self.agent, 6, status=Call.Status.FAILED)
        make_call(self.other, 7, status=Call.Status.PENDING)  # someone else's: invisible to `agent`
        self.client.force_authenticate(self.agent)
        data = self.client.get("/api/calls/queue-status/").data
        self.assertEqual(data, {"awaiting_import": 0, "in_queue": 1, "processing": 1, "completed_today": 1, "failed_today": 1})
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/calls/queue-status/").status_code, 401)


    def test_stats_are_computed_over_visible_calls_only(self):
        make_call(self.agent, 10, results={"stages": {"scoring": {"quality": {"score": 80}}}})  # avg of 68.5 and 80
        Call.objects.filter(pk=self.mine.pk).update(duration_sec=100)
        Call.objects.filter(content_hash=f"{10:064d}").update(duration_sec=300)
        make_call(self.agent, 11, status=Call.Status.PENDING)
        self.client.force_authenticate(self.agent)
        data = self.client.get("/api/calls/stats/").data
        self.assertEqual(data, {"total_calls": 3, "analyzed_calls": 2, "avg_duration": 200, "avg_score": 74})
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/calls/stats/").data["total_calls"], 1)  # never counts other people's calls

    def test_stats_with_nothing_scored_gives_none_not_zero(self):
        self.client.force_authenticate(MyUser.objects.create_user("lonely", password="x"))
        self.assertEqual(self.client.get("/api/calls/stats/").data, {"total_calls": 0, "analyzed_calls": 0, "avg_duration": 0, "avg_score": None})
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/calls/stats/").status_code, 401)
