from django.core.management.base import BaseCommand

from modules.privacy.defaults import install
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Install the data protection defaults: data categories (never overwrites)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=None)

    def handle(self, *args, entity=None, **options):
        for e in Entity.objects.filter(pk=entity) if entity else Entity.objects.all():
            self.stdout.write(f"{e}: {install(e)}")
