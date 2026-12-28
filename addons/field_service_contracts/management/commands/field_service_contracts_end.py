from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "End the service contracts past their end date or with no hour left."

    def handle(self, *args, **kw):
        from addons.field_service_contracts.services import end_due
        self.stdout.write(f"{end_due()} contract(s) ended")
