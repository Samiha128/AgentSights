import os
import tempfile
from datetime import date, datetime, timedelta, timezone
from unittest import mock

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APITestCase

from calls.models import Call
from users.models import MyUser

from . import services
from .models import Report

TMP = tempfile.mkdtemp()


def results(score, sentiment="positive", intent="billing", csat=4.0):
    return {"schema_version": 1, "stages": {
        "sentiment": {"status": "ok", "summary": {"overall": sentiment, "score": 0.5, "trajectory": "stable"}},
        "llm": {"status": "ok", "analysis": {"intent": intent, "resolution": "resolved", "strengths": ["Clear greeting"],
                                              "improvements": ["Confirm next steps"], "coaching": ["Summarise before closing"], "rubric": []}},
        "scoring": {"status": "ok", "quality": {"score": score}, "csat": {"score": csat}, "skills": {"Empathy": 80}},
    }}


def make_call(agent, n, day: date, score, **kw):
    call = Call.objects.create(agent=agent, audio_file=f"r{n}.wav", original_filename=f"r{n}.wav", file_size=1, content_hash=f"{n:064d}",
                               status=Call.Status.COMPLETED, results=results(score, **kw), duration_sec=300)
    Call.objects.filter(pk=call.pk).update(created_at=datetime(day.year, day.month, day.day, 10, tzinfo=timezone.utc))
    return call


class PeriodTests(SimpleTestCase):
    def test_defaults_end_today_and_cover_the_usual_length(self):
        today = date(2024, 4, 22)
        self.assertEqual(services.resolve_period("weekly", None, None, today), (date(2024, 4, 16), today))
        self.assertEqual(services.resolve_period("monthly", None, None, today), (date(2024, 3, 24), today))

    def test_explicit_dates_win(self):
        self.assertEqual(services.resolve_period("weekly", date(2024, 4, 1), date(2024, 4, 3)), (date(2024, 4, 1), date(2024, 4, 3)))

    def test_bad_ranges_are_refused(self):
        with self.assertRaises(services.ReportError):
            services.resolve_period("weekly", date(2024, 4, 5), date(2024, 4, 1))
        with self.assertRaises(services.ReportError):
            services.resolve_period("monthly", date(2020, 1, 1), date(2024, 1, 1))

    def test_period_text(self):
        self.assertEqual(services.format_period(date(2024, 4, 15), date(2024, 4, 21)), "Apr 15 – Apr 21, 2024")


@override_settings(MEDIA_ROOT=TMP)
@mock.patch.dict(os.environ, {"LLM_API_KEY": ""})  # no key: the summary comes from the template, never from the network
class ReportApiTests(APITestCase):
    START, END = date(2024, 4, 15), date(2024, 4, 21)

    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.head = MyUser.objects.create_user("head", password="x", role=MyUser.Role.HEAD)
        self.other_head = MyUser.objects.create_user("head2", password="x", role=MyUser.Role.HEAD)
        self.agent = MyUser.objects.create_user("agent", password="x", reporting_to=self.head, first_name="Alex", last_name="Rivera", email="alex@x.com")
        self.peer = MyUser.objects.create_user("peer", password="x", reporting_to=self.head)
        self.stranger = MyUser.objects.create_user("stranger", password="x", reporting_to=self.other_head)
        make_call(self.agent, 1, date(2024, 4, 16), 80, sentiment="positive")
        make_call(self.agent, 2, date(2024, 4, 18), 90, sentiment="negative", intent="technical_issue", csat=3.0)
        make_call(self.agent, 3, date(2024, 4, 30), 10)               # outside the period: must not count
        make_call(self.agent, 4, date(2024, 4, 9), 70)                # inside the PREVIOUS period (Apr 8-14)
        make_call(self.peer, 5, date(2024, 4, 17), 60)

    def body(self, **over):
        data = {"agent_id": self.agent.pk, "report_type": "week", "start_date": self.START.isoformat(), "end_date": self.END.isoformat()}
        data.update(over)
        return data

    def generate(self, user, **over):
        self.client.force_authenticate(user)
        return self.client.post("/api/reports/generate/", self.body(**over), format="json")

    def test_report_numbers_come_from_the_calls_of_the_period_only(self):
        r = self.generate(self.agent)
        self.assertEqual(r.status_code, 201, r.data)
        d = r.data
        self.assertEqual((d["type"], d["totalCalls"], d["score"], d["overallScore"]), ("weekly", 2, 85, 85))
        self.assertEqual((d["positivePercent"], d["negativePercent"]), (50, 50))
        self.assertEqual(d["csatScore"], 3.5)
        self.assertEqual(d["avgCallDuration"], "5:00")
        self.assertEqual(d["period"], "Apr 15 – Apr 21, 2024")
        self.assertEqual({t["topic"] for t in d["topics"]}, {"Billing", "Technical issue"})
        self.assertEqual(d["trend"], "up")                 # 85 now vs 70 the week before
        self.assertEqual(d["percentile"], 100)             # 85 vs peer 60 (same head)
        self.assertEqual(d["strengths"], ["Clear greeting"])
        self.assertFalse(d["aiGenerated"])                 # no key: honest label
        self.assertIn("85/100", d["executiveSummary"])

    def test_regenerating_the_same_period_updates_instead_of_duplicating(self):
        self.assertEqual(self.generate(self.agent).status_code, 201)
        self.assertEqual(self.generate(self.agent).status_code, 200)
        self.assertEqual(Report.objects.count(), 1)

    def test_empty_period_gives_a_valid_empty_report(self):
        r = self.generate(self.agent, start_date="2023-01-01", end_date="2023-01-07")
        self.assertEqual((r.status_code, r.data["totalCalls"], r.data["score"], r.data["rating"]), (201, 0, None, "unknown"))

    def test_bad_input_is_a_400_not_a_crash(self):
        self.assertEqual(self.generate(self.agent, report_type="yearly").status_code, 400)
        self.assertEqual(self.generate(self.agent, start_date="2024-05-01").status_code, 400)  # after end_date
        self.assertEqual(self.generate(self.agent, start_date="not-a-date").status_code, 400)

    # ── who may generate ──
    def test_agent_generates_only_for_themselves(self):
        self.assertEqual(self.generate(self.agent, agent_id=None).status_code, 400)  # null id is invalid input
        self.client.force_authenticate(self.agent)
        no_id = {k: v for k, v in self.body().items() if k != "agent_id"}
        self.assertEqual(self.client.post("/api/reports/generate/", no_id, format="json").status_code, 201)
        self.assertEqual(self.generate(self.agent, agent_id=self.peer.pk).status_code, 404)  # not even visible

    def test_head_generates_for_their_agents_only(self):
        self.assertEqual(self.generate(self.head).status_code, 201)
        self.assertEqual(self.generate(self.head, agent_id=self.stranger.pk).status_code, 404)

    def test_admin_generates_for_anyone_and_not_for_non_agents(self):
        self.assertEqual(self.generate(self.admin, agent_id=self.stranger.pk).status_code, 201)
        self.assertEqual(self.generate(self.admin, agent_id=self.head.pk).status_code, 400)

    def test_anonymous_is_rejected(self):
        self.client.force_authenticate(None)
        for method, url in (("post", "/api/reports/generate/"), ("get", "/api/reports/all/"), ("get", "/api/reports/my-reports/"), ("get", "/api/reports/1/")):
            self.assertEqual(getattr(self.client, method)(url).status_code, 401, url)

    # ── who may read ──
    def test_read_visibility_matrix(self):
        mine = self.generate(self.agent).data["id"]
        theirs = self.generate(self.admin, agent_id=self.stranger.pk).data["id"]

        def ids(user, url):
            self.client.force_authenticate(user)
            return [r["id"] for r in self.client.get(url).data["results"]]

        self.assertEqual(ids(self.agent, "/api/reports/my-reports/"), [mine])
        self.assertEqual(ids(self.agent, "/api/reports/all/"), [mine])
        self.assertEqual(ids(self.head, "/api/reports/all/"), [mine])               # not the stranger's
        self.assertEqual(sorted(ids(self.admin, "/api/reports/all/")), sorted([mine, theirs]))
        self.assertEqual(ids(self.head, f"/api/reports/agent/{self.agent.pk}/"), [mine])
        self.client.force_authenticate(self.head)
        self.assertEqual(self.client.get(f"/api/reports/agent/{self.stranger.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/reports/{theirs}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/reports/{mine}/").status_code, 200)
        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.get(f"/api/reports/{mine}/").status_code, 404)

    def test_list_is_light_and_detail_is_complete(self):
        rid = self.generate(self.agent).data["id"]
        self.client.force_authenticate(self.agent)
        row = self.client.get("/api/reports/my-reports/").data["results"][0]
        self.assertNotIn("executiveSummary", row)
        self.assertNotIn("topSkills", row)
        detail = self.client.get(f"/api/reports/{rid}/").data
        for key in ("executiveSummary", "topSkills", "strengths", "improvements", "recommendations", "topics", "consistencyScore"):
            self.assertIn(key, detail)

    def test_agent_email_is_not_in_other_places_than_the_report_owner(self):
        self.generate(self.agent)
        self.client.force_authenticate(self.head)
        self.assertEqual(self.client.get("/api/reports/all/").data["results"][0]["agentEmail"], "alex@x.com")

    # ── LLM summary ──
    @mock.patch.dict(os.environ, {"LLM_API_KEY": "test-key-not-real"})
    def test_llm_failure_does_not_block_the_report(self):
        with mock.patch("ai.llm_client._httpx_send", side_effect=TimeoutError()), mock.patch("time.sleep"):
            r = self.generate(self.agent)
        self.assertEqual(r.status_code, 201)
        self.assertFalse(r.data["aiGenerated"])
