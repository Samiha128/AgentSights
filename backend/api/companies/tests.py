from rest_framework.test import APITestCase

from users.models import MyUser

from .models import Company


class CompanyApiTests(APITestCase):
    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.head = MyUser.objects.create_user("head", password="x", role=MyUser.Role.HEAD)
        self.agent = MyUser.objects.create_user("agent", password="x")

    def as_(self, user):
        self.client.force_authenticate(user)
        return self.client

    def test_only_admin_can_use_the_companies_api(self):
        for user in (self.head, self.agent):
            c = self.as_(user)
            self.assertEqual(c.get("/api/companies/all/").status_code, 403)
            self.assertEqual(c.post("/api/companies/create/", {"name": "X"}, format="json").status_code, 403)

    def test_admin_creates_lists_updates(self):
        c = self.as_(self.admin)
        r = c.post("/api/companies/create/", {"name": "Acme", "industry": "Retail", "phone_number": "0600"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        pk = r.data["id"]
        self.assertEqual(c.get("/api/companies/all/").data["results"][0]["name"], "Acme")
        r = c.patch(f"/api/companies/{pk}/", {"industry": "Telecom"}, format="json")
        self.assertEqual((r.status_code, r.data["industry"], r.data["phone"]), (200, "Telecom", "0600"))

    def test_name_is_unique_and_required(self):
        c = self.as_(self.admin)
        self.assertEqual(c.post("/api/companies/create/", {"name": "Acme"}, format="json").status_code, 201)
        self.assertEqual(c.post("/api/companies/create/", {"name": "Acme"}, format="json").status_code, 400)
        self.assertEqual(c.post("/api/companies/create/", {"name": "  "}, format="json").status_code, 400)

    def test_employees_counts_only_active_members(self):
        co = Company.objects.create(name="Acme")
        MyUser.objects.filter(pk=self.agent.pk).update(company=co)
        MyUser.objects.create_user("gone", password="x", company=co, is_active=False)
        r = self.as_(self.admin).get("/api/companies/all/")
        self.assertEqual(r.data["results"][0]["employees"], 1)
        self.assertEqual(self.client.get(f"/api/companies/{co.pk}/").data["employees"], 1)

    def test_cannot_delete_a_company_with_users_but_can_delete_an_empty_one(self):
        used = Company.objects.create(name="Used")
        MyUser.objects.filter(pk=self.agent.pk).update(company=used)
        empty = Company.objects.create(name="Empty")
        c = self.as_(self.admin)
        self.assertEqual(c.delete(f"/api/companies/{used.pk}/").status_code, 409)
        self.assertEqual(c.delete(f"/api/companies/{empty.pk}/").status_code, 204)
        self.assertFalse(Company.objects.filter(pk=empty.pk).exists())

    def test_unauthenticated_is_rejected(self):
        self.assertIn(self.client.get("/api/companies/all/").status_code, (401, 403))


class UserCompanyTests(APITestCase):
    def setUp(self):
        self.admin = MyUser.objects.create_superuser("admin", "a@x.com", "x")
        self.co = Company.objects.create(name="Acme")
        self.other = Company.objects.create(name="Other")
        self.head = MyUser.objects.create_user("head", password="x", role=MyUser.Role.HEAD, company=self.co)

    def test_agent_created_by_head_inherits_the_heads_company_even_if_body_says_otherwise(self):
        self.client.force_authenticate(self.head)
        body = {"username": "n", "email": "n@x.com", "password": "Str0ng-pass-123", "phone": "0611", "company": self.other.pk}
        r = self.client.post("/api/users/create-agent/", body, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data["company"], r.data["company_name"], r.data["phone"]), (self.co.pk, "Acme", "0611"))

    def test_admin_can_assign_company_and_phone_but_head_cannot_change_company(self):
        agent = MyUser.objects.create_user("a", password="x", reporting_to=self.head)
        self.client.force_authenticate(self.admin)
        r = self.client.patch(f"/api/users/{agent.pk}/", {"company": self.co.pk, "phone": "07"}, format="json")
        self.assertEqual((r.status_code, r.data["company_name"]), (200, "Acme"))
        self.client.force_authenticate(self.head)
        self.assertEqual(self.client.patch(f"/api/users/{agent.pk}/", {"company": self.other.pk}, format="json").status_code, 403)
        self.assertEqual(self.client.patch(f"/api/users/{agent.pk}/", {"phone": "08"}, format="json").status_code, 200)

    def test_deleting_a_company_is_blocked_so_users_never_lose_it_silently(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(f"/api/companies/{self.co.pk}/").status_code, 409)
