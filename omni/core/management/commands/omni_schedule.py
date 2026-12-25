"""List the scheduled tasks of the loaded modules, as cron lines (servers without Celery beat)."""
import sys
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from omni.scheduler import jobs


class Command(BaseCommand):
    help = "Print the crontab lines of the scheduled tasks declared in the manifests."

    def handle(self, *args, **options):
        root = Path(settings.BASE_DIR)
        for job in jobs():
            self.stdout.write(f"{job.schedule} cd {root} && {sys.executable} manage.py {job.command}"
                              f"  # {job.module}.{job.name}")
