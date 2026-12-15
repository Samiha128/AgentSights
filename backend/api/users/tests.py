from rest_framework.test import APITestCase

from .models import MyUser

PASSWORD = "Str0ng-pass-123"


class UserApiBase(APITestCase):
    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.head1 = MyUser.objects.create_user("head1", password="x", role=MyUser.Role.HEAD)
        self.head2 = MyUser.objects.create_user("head2", password="x", role=MyUser.Role.HEAD)
        self.a1 = MyUser.objects.create_user("a1", password="x", reporting_to=self.head1)
        self.a2 = MyUser.objects.create_user("a2", password="x", reporting_to=self.head2)

    def as_(self, user):
        self.client.force_authenticate(user)
        return self.client

    def new_agent(self, **over):
        data = {"username": "new", "email": "n@x.com", "password": PASSWORD}
        data.update(over)
        return data


class ListingTests(UserApiBase):
    def names(self, response):
        return sorted(u["username"] for u in response.data["results"])

    def test_admin_sees_everyone_and_can_filter_by_role(self):
        self.assertEqual(len(self.names(self.as_(self.admin).get("/api/users/all/"))), 5)
        self.assertEqual(self.names(self.client.get("/api/users/all/?role=agent")), ["a1", "a2"])

    def test_head_sees_only_themselves_and_their_own_agents(self):
        self.assertEqual(self.names(self.as_(self.head1).get("/api/users/all/")), ["a1", "head1"])
        self.assertEqual(self.names(self.client.get("/api/users/subordinates/")), ["a1"])

    def test_agent_cannot_list_users(self):
        c = self.as_(self.a1)
        self.assertEqual(c.get("/api/users/all/").status_code, 403)
        self.assertEqual(c.get("/api/users/subordinates/").status_code, 403)

    def test_admin_subordinates_are_all_agents(self):
        self.assertEqual(self.names(self.as_(self.admin).get("/api/users/subordinates/")), ["a1", "a2"])

    def test_nobody_sees_password_hashes(self):
        body = str(self.as_(self.admin).get("/api/users/all/").data)
        self.assertNotIn("pbkdf2", body)
        self.assertNotIn("password", body)


class CreationTests(UserApiBase):
    def test_head_creates_an_agent_always_under_themselves(self):
        r = self.as_(self.head1).post("/api/users/create-agent/", self.new_agent(reporting_to=self.head2.pk), format="json")
        self.assertEqual(r.status_code, 201, r.data)
        user = MyUser.objects.get(username="new")
        self.assertEqual((user.role, user.reporting_to), (MyUser.Role.AGENT, self.head1))  # the body's reporting_to is ignored
        self.assertTrue(user.check_password(PASSWORD))  # stored hashed, and it works

    def test_admin_can_choose_the_head_of_an_agent(self):
        r = self.as_(self.admin).post("/api/users/create-agent/", self.new_agent(reporting_to=self.head2.pk), format="json")
        self.assertEqual(MyUser.objects.get(username="new").reporting_to, self.head2)
        self.assertEqual(r.data["reporting_to_name"], "head2")

    def test_reporting_to_must_be_a_head(self):
        r = self.as_(self.admin).post("/api/users/create-agent/", self.new_agent(reporting_to=self.a1.pk), format="json")
        self.assertEqual(r.status_code, 400)

    def test_role_in_the_body_cannot_escalate_privileges(self):
        self.as_(self.head1).post("/api/users/create-agent/", self.new_agent(role="admin", is_superuser=True, is_staff=True), format="json")
        user = MyUser.objects.get(username="new")
        self.assertEqual(user.role, MyUser.Role.AGENT)
        self.assertFalse(user.is_superuser or user.is_staff)

    def test_only_admin_creates_heads(self):
        self.assertEqual(self.as_(self.head1).post("/api/users/create-head/", self.new_agent(), format="json").status_code, 403)
        self.assertEqual(self.as_(self.a1).post("/api/users/create-head/", self.new_agent(), format="json").status_code, 403)
        r = self.as_(self.admin).post("/api/users/create-head/", self.new_agent(reporting_to=self.head1.pk), format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual((MyUser.objects.get(username="new").role, MyUser.objects.get(username="new").reporting_to), (MyUser.Role.HEAD, None))

    def test_agents_cannot_create_anyone(self):
        self.assertEqual(self.as_(self.a1).post("/api/users/create-agent/", self.new_agent(), format="json").status_code, 403)

    def test_weak_password_is_rejected(self):
        for bad in ("123", "password", "12345678"):
            r = self.as_(self.admin).post("/api/users/create-agent/", self.new_agent(password=bad), format="json")
            self.assertEqual(r.status_code, 400, bad)

    def test_duplicate_username_is_rejected(self):
        self.assertEqual(self.as_(self.admin).post("/api/users/create-agent/", self.new_agent(username="a1"), format="json").status_code, 400)


class DetailTests(UserApiBase):
    def url(self, user):
        return f"/api/users/{user.pk}/"

    def test_visibility_matrix_uses_404_not_403(self):
        self.assertEqual(self.as_(self.a1).get(self.url(self.a1)).status_code, 200)
        self.assertEqual(self.client.get(self.url(self.a2)).status_code, 404)
        self.assertEqual(self.as_(self.head1).get(self.url(self.a1)).status_code, 200)
        self.assertEqual(self.client.get(self.url(self.a2)).status_code, 404)
        self.assertEqual(self.as_(self.admin).get(self.url(self.a2)).status_code, 200)

    def test_agent_can_edit_own_name_but_not_role_or_boss(self):
        c = self.as_(self.a1)
        self.assertEqual(c.patch(self.url(self.a1), {"first_name": "Alex"}, format="json").status_code, 200)
        for field, value in (("role", "admin"), ("reporting_to", self.head2.pk), ("is_active", False)):
            self.assertEqual(c.patch(self.url(self.a1), {field: value}, format="json").status_code, 403, field)
        self.a1.refresh_from_db()
        self.assertEqual((self.a1.first_name, self.a1.role, self.a1.reporting_to), ("Alex", MyUser.Role.AGENT, self.head1))

    def test_head_can_deactivate_their_agent_but_not_change_the_role(self):
        c = self.as_(self.head1)
        self.assertEqual(c.patch(self.url(self.a1), {"is_active": False}, format="json").status_code, 200)
        self.assertEqual(c.patch(self.url(self.a1), {"role": "admin"}, format="json").status_code, 403)
        self.assertEqual(c.patch(self.url(self.a2), {"is_active": False}, format="json").status_code, 404)

    def test_admin_can_move_an_agent_to_another_head(self):
        r = self.as_(self.admin).patch(self.url(self.a1), {"reporting_to": self.head2.pk}, format="json")
        self.assertEqual(r.status_code, 200)
        self.a1.refresh_from_db()
        self.assertEqual(self.a1.reporting_to, self.head2)

    def test_promoting_an_agent_removes_the_stale_boss(self):
        self.as_(self.admin).patch(self.url(self.a1), {"role": "head_of_department"}, format="json")
        self.a1.refresh_from_db()
        self.assertEqual((self.a1.role, self.a1.reporting_to), (MyUser.Role.HEAD, None))

    def test_nobody_can_deactivate_themselves(self):
        self.assertEqual(self.as_(self.head1).patch(self.url(self.head1), {"is_active": False}, format="json").status_code, 403)
        self.assertEqual(self.as_(self.admin).delete(self.url(self.admin)).status_code, 403)

    def test_delete_is_admin_only_and_soft(self):
        self.assertEqual(self.as_(self.head1).delete(self.url(self.a1)).status_code, 403)
        self.assertEqual(self.as_(self.admin).delete(self.url(self.a1)).status_code, 204)
        self.a1.refresh_from_db()
        self.assertFalse(self.a1.is_active)  # still in the database: their calls keep an owner

    def test_unauthenticated_requests_are_rejected(self):
        self.client.force_authenticate(None)
        for method, url in (("get", "/api/users/all/"), ("get", self.url(self.a1)), ("post", "/api/users/create-agent/")):
            self.assertEqual(getattr(self.client, method)(url).status_code, 401, url)
