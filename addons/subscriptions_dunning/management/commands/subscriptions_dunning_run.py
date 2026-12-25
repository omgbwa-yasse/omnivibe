from django.core.management.base import BaseCommand

from addons.subscriptions_dunning import services as s
from omni.core.activation import is_enabled
from omni.core.models import Entity


class Command(BaseCommand):
    help = "Remind unpaid subscription invoices and suspend the late ones (daily task)."

    def handle(self, *args, **o):
        for e in Entity.objects.all():
            if is_enabled(s.NAME, e.pk):
                r = s.run(e.pk)
                if any(r.values()):
                    self.stdout.write(f"{e.name}: {r}")
