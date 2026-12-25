"""Synchronises every active e-mail account and sends the queue (every P08 minutes); --daily purges the trash."""
from django.core.management.base import BaseCommand

from omni.core.models import Entity


class Command(BaseCommand):
    help = "Webmail: import new messages, send the queue (--daily: purge the trash)."

    def add_arguments(self, parser):
        parser.add_argument("--daily", action="store_true")

    def handle(self, *args, **opts):
        from modules.webmail import services as s
        from omni.core.activation import is_enabled
        for e in Entity.objects.all():
            if not is_enabled("webmail", e.pk):
                continue
            for r in s.sync_entity(e.pk):
                self.stdout.write(f"{r.account}: +{r.imported} doublons {r.duplicates} envoyés {r.sent}"
                                  + ("" if r.ok else f" ERREUR {r.error}"))
            if opts["daily"]:
                self.stdout.write(f"{e}: {s.daily(e.pk)}")
