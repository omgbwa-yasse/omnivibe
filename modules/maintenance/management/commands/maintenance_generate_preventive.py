"""A12 — daily generation of due preventive and regulatory work orders (scheduled 06:00)."""
from django.core.management.base import BaseCommand

from modules.maintenance.services.work import generate_due_preventive


class Command(BaseCommand):
    help = "Create the work orders of due maintenance plans (one open order per plan at most)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=None)

    def handle(self, *args, entity=None, **options):
        created = generate_due_preventive(entity_id=entity)
        self.stdout.write(f"{len(created)} work order(s) created")
