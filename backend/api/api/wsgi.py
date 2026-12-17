import logging
import os
import tempfile

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api.settings")
application = get_wsgi_application()

log = logging.getLogger(__name__)


def _bootstrap_demo() -> None:
    """
    Hosted demo only (DEMO_MODE=1): make sure the database exists and the demo accounts are seeded, WHATEVER the host's
    start command is. Some hosts ignore the Dockerfile CMD and run only `migrate` + `gunicorn`, which left the demo
    without users ("Invalid username or password"). It is idempotent, and a file lock keeps the gunicorn workers from
    seeding at the same time (SQLite allows one writer).
    """
    from django.core.management import call_command

    from users.models import MyUser

    lock_path = os.path.join(tempfile.gettempdir(), "agentsights_demo_seed.lock")
    with open(lock_path, "w") as lock:
        try:
            import fcntl  # not available on Windows; the hosted demo runs on Linux

            fcntl.flock(lock, fcntl.LOCK_EX)
        except ImportError:
            pass
        try:
            call_command("migrate", interactive=False, verbosity=0)  # no-op when the host already migrated
            if not MyUser.objects.filter(username="demo_agent").exists():
                call_command("seed_demo")
        except Exception:  # never stop the server from starting because of the demo data
            log.exception("demo bootstrap failed")


if os.getenv("DEMO_MODE") == "1":
    _bootstrap_demo()
