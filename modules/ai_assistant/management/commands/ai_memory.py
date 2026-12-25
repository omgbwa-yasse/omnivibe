from django.core.management.base import BaseCommand

from modules.ai_assistant import memory


class Command(BaseCommand):
    help = "Module 8: sum up the conversations left idle and file them in memory; purge expired memories."

    def handle(self, *args, **opts):
        done, purged = memory.summarize_idle(), memory.purge()
        self.stdout.write(f"summarized: {done}, expired memories purged: {purged}")
