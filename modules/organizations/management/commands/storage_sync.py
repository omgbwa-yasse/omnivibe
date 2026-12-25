"""Redundancy of the storage spaces: check every space, add missing copies, retry, verify a sample."""
from django.core.management.base import BaseCommand

from omni.storage.replication import sync_all


class Command(BaseCommand):
    help = "Check the storage spaces and bring their redundant copies up to date."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=None)
        parser.add_argument("--verify", type=int, default=20, help="copies whose fingerprint is verified")

    def handle(self, *args, entity=None, verify=20, **options):
        out = sync_all(verify_sample=verify, entity_id=entity)
        self.stdout.write(" ".join(f"{k}={v}" for k, v in out.items()))
