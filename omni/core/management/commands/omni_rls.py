"""Row-Level Security on PostgreSQL (see omni/core/rls.py)."""
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from omni.core import rls


class Command(BaseCommand):
    help = "Create, drop or show the PostgreSQL Row-Level Security policies of the entity-scoped tables."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=["sql", "enable", "disable", "status"])

    def handle(self, *args, action, **options):
        if action == "sql":
            self.stdout.write("\n".join(rls.enable_sql()))
            return
        if connection.vendor != "postgresql":
            raise CommandError(f"Row-Level Security needs PostgreSQL (current database: {connection.vendor}).")
        if action == "status":
            with connection.cursor() as cur:
                cur.execute("SELECT tablename FROM pg_policies WHERE policyname = %s", [rls.POLICY])
                done = {r[0] for r in cur.fetchall()}
            tables = [t for t, _c, _n in rls.scoped_tables()]
            for t in tables:
                self.stdout.write(f"{'on ' if t in done else 'off'}  {t}")
            self.stdout.write(f"{len(done & set(tables))}/{len(tables)} tables protected")
            return
        statements = rls.enable_sql() if action == "enable" else rls.disable_sql()
        with transaction.atomic(), connection.cursor() as cur:
            for sql in statements:
                cur.execute(sql)
        self.stdout.write(self.style.SUCCESS(f"{action}: {len(rls.scoped_tables())} tables"))
        if action == "enable":
            self.stdout.write("Set OMNI_RLS=1 so that every request tells PostgreSQL the user's entities.")
