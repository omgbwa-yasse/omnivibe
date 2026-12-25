"""Daily task of module 15: retention purge (RG10) and unit channels (RG07)."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Chat: purge messages past the retention, update unit channels."

    def handle(self, *args, **opts):
        from modules.chat.services import daily
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if is_enabled("chat", e.pk):
                self.stdout.write(f"{e}: {daily(e.pk)}")
