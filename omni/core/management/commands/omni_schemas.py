"""Move each application's tables into its PostgreSQL schema (one schema per application)."""
from django.core.management.base import BaseCommand

from omni.core import schemas


class Command(BaseCommand):
    help = "Create one PostgreSQL schema per application and move its tables there (--dry-run: plan only)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, dry_run=False, **options):
        if not schemas.enabled():
            self.stdout.write("PostgreSQL with OMNI_DB_SCHEMAS_ENABLED=1 is required: nothing to do.")
            return
        moves = schemas.apply(dry_run=dry_run)
        for table, src, dst in moves:
            self.stdout.write(f"{src}.{table} → {dst}")
        self.stdout.write(self.style.SUCCESS(
            f"{len(moves)} table(s) {'to move' if dry_run else 'moved'}; search_path: {schemas.search_path()}"))
