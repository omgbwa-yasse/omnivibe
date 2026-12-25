from django.core.management.base import BaseCommand

from addons.archives_fulltext import services as s


class Command(BaseCommand):
    help = "Index the text of archived documents not indexed yet (--force: read every file again)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int)
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **o):
        n = s.reindex(o.get("entity"), force=o["force"])
        self.stdout.write(f"{n} document(s) indexed")
