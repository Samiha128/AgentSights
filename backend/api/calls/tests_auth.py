"""
Authentication w Authorization: 3 as2ila mn3zlin (kol wa7ed fih tests dyalo):
  - Authentication : chkon nta? (bla credentials / password ghalat / compte m7yd)
  - Authorization  : wach 3ndk l7a9 f had l-action? (role)
  - Isolation      : wach t9dr tchouf data dyal ghirek? (404, machi 403, bach ma n3tiwch l-ma3loma beli kayn)

Hna kan-sta3mlo login 7a9i9i (JWT cookies) machi force_authenticate: force_authenticate kay-tjawz l-authentication
koulha, donc ma kay-9issch walo mn hadchi.
"""
import tempfile

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from users.models import MyUser

from .models import Call
from .tests import wav_upload

TMP = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP)
class AuthenticationTests(APITestCase):
    """Real login (cookies), no force_authenticate: force_authenticate skips the whole authentication layer."""

    def setUp(self):
        self.agent = MyUser.objects.create_user("agent", password="s3cret-pass")
        cache.clear()  # the login throttle lives in the cache

    def login(self, username="agent", password="s3cret-pass"):
        return self.client.post("/api/users/login/", {"username": username, "password": password}, format="json")

    def test_no_credentials_is_rejected_everywhere(self):
        for method, url in (("get", "/api/calls/"), ("get", "/api/calls/1/"), ("post", "/api/calls/upload/"), ("get", "/api/users/me/")):
            r = getattr(self.client, method)(url)
            self.assertEqual(r.status_code, 401, f"{method} {url}")

    def test_login_sets_httponly_cookies_and_unlocks_the_api(self):
        r = self.login()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["user"]["username"], "agent")
        for name in ("access_token", "refresh_token"):
            self.assertTrue(r.cookies[name]["httponly"], name)
            self.assertNotIn(name, r.data)  # tokens are never in the JSON body, JavaScript must not see them
        self.assertEqual(r.cookies["refresh_token"]["path"], "/api/users/token/")  # sent only to the refresh endpoint
        self.assertEqual(self.client.get("/api/calls/").status_code, 200)
        self.assertEqual(self.client.get("/api/users/me/").data["username"], "agent")

    def test_response_never_leaks_the_password_hash(self):
        self.assertNotIn("password", self.login().data["user"])

    def test_wrong_password_and_unknown_user_give_the_same_answer(self):
        a, b = self.login(password="wrong"), self.login(username="ghost")
        self.assertEqual((a.status_code, b.status_code), (401, 401))
        self.assertEqual(a.data, b.data)  # do not reveal which usernames exist
        self.assertNotIn("access_token", a.cookies)

    def test_deactivated_user_cannot_log_in(self):
        self.agent.is_active = False
        self.agent.save()
        self.assertEqual(self.login().status_code, 401)

    def test_deactivated_user_is_cut_off_even_with_a_valid_token(self):
        self.login()
        self.agent.is_active = False
        self.agent.save()
        self.assertEqual(self.client.get("/api/calls/").status_code, 401)

    def test_refresh_issues_a_new_access_token_without_a_new_login(self):
        self.login()
        old = self.client.cookies["access_token"].value
        self.client.cookies.pop("access_token")
        r = self.client.post("/api/users/token/refresh/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access_token", r.cookies)
        self.assertNotEqual(r.cookies["access_token"].value, "")
        self.assertEqual(self.client.get("/api/calls/").status_code, 200)

    def test_refresh_without_cookie_or_with_garbage_is_rejected(self):
        self.assertEqual(self.client.post("/api/users/token/refresh/").status_code, 401)
        self.client.cookies["refresh_token"] = "garbage"
        self.assertEqual(self.client.post("/api/users/token/refresh/").status_code, 401)

    def test_refresh_refuses_a_deactivated_user(self):
        self.login()
        self.agent.is_active = False
        self.agent.save()
        self.assertEqual(self.client.post("/api/users/token/refresh/").status_code, 401)

    def test_logout_clears_the_cookies(self):
        self.login()
        r = self.client.post("/api/users/logout/")
        self.assertEqual(r.status_code, 204)
        self.assertEqual(r.cookies["access_token"].value, "")
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/calls/").status_code, 401)

    def test_a_garbage_access_cookie_is_rejected_not_a_server_error(self):
        self.client.cookies["access_token"] = "not.a.jwt"
        self.assertEqual(self.client.get("/api/calls/").status_code, 401)

    def test_basic_auth_is_no_longer_accepted(self):
        import base64
        token = base64.b64encode(b"agent:s3cret-pass").decode()
        self.assertEqual(self.client.get("/api/calls/", HTTP_AUTHORIZATION=f"Basic {token}").status_code, 401)

    def test_login_is_rate_limited(self):
        codes = [self.login(password="wrong").status_code for _ in range(12)]
        self.assertEqual(codes[:10], [401] * 10)
        self.assertEqual(codes[10], 429)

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
