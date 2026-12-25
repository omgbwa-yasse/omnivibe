import datetime as dt

from django.core.management.base import BaseCommand
from django.utils import timezone

from omni.core.settings import get_setting

from ...models import GeneratedFile


class Command(BaseCommand):
    help = "Delete the files produced by the assistant after P01 days."

    def handle(self, *args, **opts):
        n = 0
        for eid in GeneratedFile.objects.values_list("entity_id", flat=True).distinct():
            days = int(get_setting("ai_skills", "file_days", entity=eid) or 30)
            n += GeneratedFile.objects.filter(
                entity_id=eid, created_at__lt=timezone.now() - dt.timedelta(days=days)
            ).delete()[0]
        self.stdout.write(f"{n} fichier(s) supprimé(s)")
