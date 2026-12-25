from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Prepare the draft restocking orders of every entity where the add-on runs with P01 (auto_draft)."

    def handle(self, *args, **opts):
        from addons.purchases_stock.services import NAME, create_orders
        from omni.core.activation import is_enabled
        from omni.core.models import Entity
        from omni.core.settings import get_setting

        n = 0
        for e in Entity.objects.all():
            if is_enabled(NAME, e.pk) and get_setting(NAME, "auto_draft", entity=e):
                n += len(create_orders(e))
        self.stdout.write(f"{n} draft order(s)")
