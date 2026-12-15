"""
Migration tests: l-migrations hiya "code" li kaytbbq 3la DB dyal prod, w ila tkssrat kayweqf deploy kamel.
Jouj dyal l-mochkil kay-ttkrrou:
  1) chi wa7ed bddel model w nsa ydir migration  -> DB 3ndo 7aja w code 3ndo 7aja okhra.
  2) migration katkhdm 3la DB far8a walakin tay7 3la DB 3amra (hna ma ghadich n-ghttiw hadchi, 7it daba ma kayn data).
Hna n-9iso (1) w nt2kdo bli migrations kat-tkhdm men zero l-akhir w men l-akhir l-zero.
"""
from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class MigrationTests(TransactionTestCase):
    # TransactionTestCase: l-migration executor kaybddl schema, w TestCase kaydir kolchi f transaction wa7da.

    def test_no_model_change_is_missing_a_migration(self):
        out = StringIO()
        try:
            call_command("makemigrations", "--check", "--dry-run", stdout=out)
        except SystemExit:
            self.fail(f"Model changed without a migration. Run `python manage.py makemigrations`.\n{out.getvalue()}")

    def test_migrate_all_the_way_back_and_forward(self):
        executor = MigrationExecutor(connection)
        targets = [key for key in executor.loader.graph.leaf_nodes() if key[0] in ("users", "calls", "reports", "companies")]
        zero = [(app, None) for app, _ in targets]
        try:
            executor.migrate(zero)  # backward: kol migration 3ndha reverse khddam
            MigrationExecutor(connection).migrate(targets)  # forward mn zero
        finally:
            # nrj3o DB l-7ala l-9ima l-tests lokhra, hta ila tkssrat chi 7aja.
            MigrationExecutor(connection).migrate(targets)

        loader_after = MigrationExecutor(connection).loader
        self.assertFalse(loader_after.detect_conflicts(), "Two migrations share the same parent (conflict).")
