"""RG06 — publish the scheduled pages whose time has come."""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Publish scheduled website pages"

    def handle(self, *args, **opts):
        from modules.website.services import publish_due

        self.stdout.write(f"{publish_due()} page(s) published")
