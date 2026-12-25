from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from modules.dashboards import defaults
from omni.core.models import Entity


class Command(BaseCommand):
    help = "F10: install the delivered 'Management' dashboard (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, help="Entity id (default: every entity)")
        parser.add_argument("--owner", help="Username of the owner (default: first superuser)")

    def handle(self, *args, entity=None, owner=None, **options):
        User = get_user_model()
        user = User.objects.filter(username=owner).first() if owner else \
            User.objects.filter(is_superuser=True).order_by("pk").first()
        if user is None:
            raise CommandError("No owner: pass --owner or create a superuser.")
        for e in Entity.objects.filter(pk=entity) if entity else Entity.objects.all():
            self.stdout.write(f"{e}: {defaults.install(e, user)}")
