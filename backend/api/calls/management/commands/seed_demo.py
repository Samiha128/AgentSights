import os
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from calls.demo import create_demo_call, load_fixture
from companies.models import Company
from reports.services import ReportError, generate_report
from reports.models import Report
from users.models import MyUser

# username, role, first, last, reports_to
PEOPLE = [
    ("demo_admin", "admin", "Alex", "Admin", None),
    ("demo_head", "head_of_department", "Hana", "Head", None),
    ("demo_agent", "agent", "Sara", "Agent", "demo_head"),
    ("demo_agent2", "agent", "Omar", "Agent", "demo_head"),
]


class Command(BaseCommand):
    help = "Create demo company, users, precomputed calls and reports. Safe to run twice (skips if the demo already exists)."

    def handle(self, *args, **options):
        if MyUser.objects.filter(username="demo_admin").exists():
            self.stdout.write("Demo data already present, nothing to do.")
            return
        password = os.getenv("DEMO_PASSWORD", "demo-AgentSights-2026")  # public on purpose: it is a showcase account
        company, _ = Company.objects.get_or_create(name="Northwind Telecom", defaults={"industry": "Telecom", "purpose": "Demo customer", "address": "Casablanca", "phone_number": "+212 600 000 000"})
        users = {}
        for username, role, first, last, boss in PEOPLE:
            u = MyUser(username=username, role=role, first_name=first, last_name=last, email=f"{username}@example.com",
                       company=company, reporting_to=users.get(boss), is_staff=role == "admin", is_superuser=role == "admin")
            u.set_password(password)
            u.save()
            users[username] = u

        entries = list(load_fixture().values())
        now = timezone.now()
        if not entries:
            self.stdout.write(self.style.WARNING("demo/demo_calls.json is empty: users were created but there are no calls (run export_demo)."))
        # spread the precomputed calls over the last days; the two agents get different halves, so both have a history
        # The sample calls are left free on demo_agent so a visitor can still press "Analyse this call".
        for i, entry in enumerate(entries):
            agent = users["demo_agent2"] if i % 2 else users["demo_agent"]
            if agent.username == "demo_agent" and i >= len(entries) - 2:
                continue
            create_demo_call(agent, entry, when=now - timedelta(days=(i * 2) % 12, hours=i))
        for agent in (users["demo_agent"], users["demo_agent2"]):
            for kind in (Report.Type.WEEKLY, Report.Type.MONTHLY):
                try:
                    generate_report(agent, kind, None, None, requested_by=users["demo_head"])
                except ReportError as exc:  # pragma: no cover
                    self.stdout.write(f"report skipped: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Demo ready. Accounts: demo_admin / demo_head / demo_agent / demo_agent2 (password from DEMO_PASSWORD)."))
