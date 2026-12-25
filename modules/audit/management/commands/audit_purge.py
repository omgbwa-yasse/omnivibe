from django.core.management.base import BaseCommand

from modules.audit.services import purge


class Command(BaseCommand):
    help = "F04 — delete journal lines older than the retention periods (P01, P02). Run nightly."

    def handle(self, *args, **options):
        actions, logins = purge()
        self.stdout.write(f"{actions} action line(s), {logins} sign-in line(s) deleted.")
