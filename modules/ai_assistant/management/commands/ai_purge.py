from django.core.management.base import BaseCommand

from modules.ai_assistant.services import purge_conversations


class Command(BaseCommand):
    help = "Delete conversations older than the retention period (P03). Run nightly."

    def handle(self, *args, **options):
        self.stdout.write(f"{purge_conversations()} conversation(s) deleted.")
