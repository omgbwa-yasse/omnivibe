from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Refresh the actual of every project budget."

    def handle(self, *args, **kw):
        from addons.budgets_projects.services import refresh_all
        self.stdout.write(f"{refresh_all()} envelope(s) refreshed")
