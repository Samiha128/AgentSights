from pathlib import Path

import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from calls.models import Call
from users.models import MyUser


class Command(BaseCommand):
    help = "Export the completed calls of one agent (the real pipeline output) to demo/demo_calls.json for DEMO_MODE."

    def add_arguments(self, parser):
        parser.add_argument("agent", help="username that analysed the sample recordings locally")
        parser.add_argument("--output", help="where to write the JSON (default: demo/demo_calls.json). Use /tmp/demo_calls.json inside Docker, where /app is read-only for the non-root user.")

    def handle(self, *args, agent, output=None, **options):
        try:
            user = MyUser.objects.get(username=agent)
        except MyUser.DoesNotExist:
            raise CommandError(f"No user named {agent!r}")
        calls = Call.objects.filter(agent=user, status=Call.Status.COMPLETED, results__isnull=False).order_by("id")
        entries = [{"filename": Path(c.original_filename).name, "content_hash": c.content_hash, "duration_sec": c.duration_sec or 0, "results": c.results} for c in calls]
        if not entries:
            raise CommandError("That agent has no completed calls. Analyse the sample calls first.")
        out = Path(output) if output else Path(settings.BASE_DIR) / "demo" / "demo_calls.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(entries, indent=1, ensure_ascii=False), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Wrote {len(entries)} calls to {out}"))
        for e in entries:
            self.stdout.write(f"  {e['filename']}  {e['duration_sec']}s")
