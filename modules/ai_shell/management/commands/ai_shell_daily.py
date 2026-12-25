"""Daily task of module 139: pending commands expire, old journal entries are purged."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "AI console: expire pending commands, purge the journal."

    def handle(self, *args, **opts):
        from modules.ai_shell.services import daily
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if is_enabled("ai_shell", e.pk):
                self.stdout.write(f"{e}: {daily(e.pk)}")
