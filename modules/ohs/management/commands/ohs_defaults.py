from django.core.management.base import BaseCommand

from omni.core.models import Entity

from ...defaults import install


class Command(BaseCommand):
    help = "Install the default references of module 128 in every entity (idempotent)."

    def handle(self, *args, **options):
        for e in Entity.objects.all():
            self.stdout.write(f"{e.pk} {install(e.pk)}")
