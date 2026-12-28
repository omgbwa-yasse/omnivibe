from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Open the delayed training reviews that are due."

    def handle(self, *args, **kw):
        from addons.training_reviews.services import open_due
        self.stdout.write(f"{open_due()} review(s) opened")
