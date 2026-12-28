from django.core.management.base import BaseCommand

from addons.quality_documents.services import reviews


class Command(BaseCommand):
    help = "Flag the documents whose periodic review is overdue."

    def handle(self, *args, **opts):
        self.stdout.write(f"{reviews()} document(s) to review")
