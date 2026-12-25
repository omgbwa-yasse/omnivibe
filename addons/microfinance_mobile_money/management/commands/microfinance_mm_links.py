from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Send the mobile money links of the instalments due soon (when P02 is on)."

    def handle(self, *args, **opts):
        from addons.microfinance_mobile_money.services import daily_links

        self.stdout.write(f"{daily_links()} link(s) sent")
