from django.core.management.base import BaseCommand

from addons.search_fulltext.services import reindex


class Command(BaseCommand):
    help = "Read the attached files not indexed yet (--force: all of them)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int)
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, entity=None, force=False, **opts):
        self.stdout.write(f"{reindex(entity, force=force)} fichier(s) lu(s)")
