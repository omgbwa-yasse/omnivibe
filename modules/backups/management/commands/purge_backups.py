from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Delete the backups older than the retention (module 141, P02); the last one of each app stays."

    def handle(self, *args, **options):
        from modules.backups.services import purge
        self.stdout.write(f"{purge()} backup(s) deleted.")
