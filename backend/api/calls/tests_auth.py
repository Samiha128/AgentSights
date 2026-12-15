"""
Authentication w Authorization: 3 as2ila mn3zlin (kol wa7ed fih tests dyalo):
  - Authentication : chkon nta? (bla credentials / password ghalat / compte m7yd)
  - Authorization  : wach 3ndk l7a9 f had l-action? (role)
  - Isolation      : wach t9dr tchouf data dyal ghirek? (404, machi 403, bach ma n3tiwch l-ma3loma beli kayn)

Hna kan-sta3mlo credentials 7a9i9iya (Basic auth) machi force_authenticate: force_authenticate kay-tjawz l-authentication
koulha, donc ma kay-9issch walo mn hadchi.
"""
import base64
import tempfile

from django.test import override_settings
from rest_framework.test import APITestCase

from users.models import MyUser

from .models import Call
from .tests import wav_upload

TMP = tempfile.mkdtemp()


def basic(username, password):
    return "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()


@override_settings(MEDIA_ROOT=TMP)
class AuthenticationTests(APITestCase):
    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="s3cret-pass")

    def get_list(self, authorization=None):
        if authorization:
            self.client.credentials(HTTP_AUTHORIZATION=authorization)
        return self.client.get("/api/calls/")

    def test_no_credentials_is_rejected_everywhere(self):
        for method, url in (("get", "/api/calls/"), ("get", "/api/calls/1/"), ("post", "/api/calls/upload/")):
            r = getattr(self.client, method)(url)
            self.assertIn(r.status_code, (401, 403), f"{method} {url}")

    def assertRejected(self, response):
        # 401 wla 403: DRF kayrj3 403 mli SessionAuthentication hiya l-awla f REST_FRAMEWORK (ma3ndhach WWW-Authenticate).
        # L-mohim hna: l-talab t-rfad. L-code dyal status machi hwa l-mohim, w tbdilo mn b3d ma ykssrch l-test.
        self.assertIn(response.status_code, (401, 403))

    def test_valid_credentials_work(self):
        self.assertEqual(self.get_list(basic("agent", "s3cret-pass")).status_code, 200)

    def test_wrong_password_is_rejected(self):
        self.assertRejected(self.get_list(basic("agent", "wrong")))

    def test_unknown_user_is_rejected(self):
        self.assertRejected(self.get_list(basic("ghost", "s3cret-pass")))

    def test_deactivated_user_is_rejected_even_with_the_right_password(self):
        """L-agent li t7yed (is_active=False) ma ykhssoch y-dkhl, 7ta ila 3ndo password s7i7."""
        self.agent.is_active = False
        self.agent.save()
        self.assertRejected(self.get_list(basic("agent", "s3cret-pass")))

    def test_new_users_default_to_the_least_privileged_role(self):
        self.assertEqual(MyUser.objects.create_user("x", password="x").role, MyUser.Role.AGENT)


@override_settings(MEDIA_ROOT=TMP)
class AuthorizationTests(APITestCase):
    """Matrice: chkon y9dr y3ml chnou."""

    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.head = MyUser.objects.create_user("head", password="x", role=MyUser.Role.HEAD)
        self.agent = MyUser.objects.create_user("agent", password="x", reporting_to=self.head)

    def upload_as(self, user):
        self.client.force_authenticate(user)
        return self.client.post("/api/calls/upload/", {"audio_file": wav_upload()}, format="multipart").status_code

    def test_only_agents_can_upload(self):
        self.assertEqual(self.upload_as(self.agent), 202)
        self.assertEqual(self.upload_as(self.head), 403)
        self.assertEqual(self.upload_as(self.admin), 403)

    def test_every_role_can_list(self):
        for user in (self.agent, self.head, self.admin):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get("/api/calls/").status_code, 200, user.username)

    def test_calls_are_read_only_through_the_api(self):
        """L-API ma fiha ta PUT/PATCH/DELETE: agent ma y9dr ybddel score wla ymss7 call."""
        call = Call.objects.create(agent=self.agent, audio_file="x.wav", original_filename="x.wav", file_size=1, content_hash="a" * 64)
        self.client.force_authenticate(self.agent)
        for method in ("put", "patch", "delete"):
            r = getattr(self.client, method)(f"/api/calls/{call.id}/", {"status": "completed"})
            self.assertEqual(r.status_code, 405, method)
        call.refresh_from_db()
        self.assertEqual(call.status, "pending")


@override_settings(MEDIA_ROOT=TMP)
class IsolationTests(APITestCase):
    """L-khta2 l-akbar f apps multi-rôles: user kaychouf data dyal ghirou."""

    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.head1 = MyUser.objects.create_user("head1", password="x", role=MyUser.Role.HEAD)
        self.head2 = MyUser.objects.create_user("head2", password="x", role=MyUser.Role.HEAD)
        self.a1 = MyUser.objects.create_user("a1", password="x", reporting_to=self.head1)
        self.a2 = MyUser.objects.create_user("a2", password="x", reporting_to=self.head2)
        self.c1 = Call.objects.create(agent=self.a1, audio_file="1.wav", original_filename="1.wav", file_size=1,
                                      content_hash="1" * 64, results={"secret": "team 1"})
        self.c2 = Call.objects.create(agent=self.a2, audio_file="2.wav", original_filename="2.wav", file_size=1,
                                      content_hash="2" * 64, results={"secret": "team 2"})

    def status_of(self, user, call):
        self.client.force_authenticate(user)
        return self.client.get(f"/api/calls/{call.id}/").status_code

    def test_detail_access_matrix(self):
        # (user, call) -> status. 404 machi 403: ma n3tiwch l-ma3loma beli l-call kayna.
        expected = [
            (self.a1, self.c1, 200), (self.a1, self.c2, 404),
            (self.head1, self.c1, 200), (self.head1, self.c2, 404),
            (self.head2, self.c1, 404), (self.head2, self.c2, 200),
            (self.admin, self.c1, 200), (self.admin, self.c2, 200),
        ]
        for user, call, status in expected:
            self.assertEqual(self.status_of(user, call), status, f"{user.username} -> call of {call.agent.username}")

    def test_other_teams_results_never_leak_into_responses(self):
        self.client.force_authenticate(self.head1)
        self.assertNotIn("team 2", self.client.get("/api/calls/").content.decode())
        self.assertNotIn("team 2", self.client.get(f"/api/calls/{self.c2.id}/").content.decode())

    def test_head_loses_access_when_the_agent_changes_team(self):
        self.a1.reporting_to = self.head2
        self.a1.save()
        self.assertEqual(self.status_of(self.head1, self.c1), 404)
        self.assertEqual(self.status_of(self.head2, self.c1), 200)

    def test_status_filter_does_not_widen_visibility(self):
        self.client.force_authenticate(self.a1)
        ids = {c["id"] for c in self.client.get("/api/calls/?status=pending").data["results"]}
        self.assertEqual(ids, {self.c1.id})
