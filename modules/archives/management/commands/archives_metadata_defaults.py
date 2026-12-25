from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...metadata_defaults import ensure_defaults


class Command(BaseCommand):
    help = "Install the default metadata referentials of module 14 (Shelve) for every entity (idempotent)."

    def handle(self, *args, **options):
        for e in Entity.objects.all():
            self.stdout.write(f"{e.name}: {ensure_defaults(e.pk)}")
