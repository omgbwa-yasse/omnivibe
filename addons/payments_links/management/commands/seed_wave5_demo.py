"""Demo data for the wave 5 add-ons (SMS / WhatsApp and mobile money links). Idempotent; messages use the « demo »
provider, nothing leaves the server."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.utils import timezone

ADDONS = ["collections_sms", "appointments_sms", "microfinance_mobile_money", "helpdesk_email_whatsapp",
          "payments_links"]


def fake_phone(contact, i: int) -> None:
    if not contact.phone:
        contact.phone = f"+237 6{70 + i % 30:02d} {(i * 37) % 100:02d} {(i * 53) % 100:02d} {(i * 71) % 100:02d}"
        contact.save(update_fields=["phone"])


class Command(BaseCommand):
    help = "Fill the demo entity with data for the wave 5 add-ons."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity, **opts):
        from addons.appointments_sms import services as appt_sms
        from addons.collections_sms import services as col_sms
        from addons.helpdesk_email_whatsapp import services as hd_inbox
        from addons.microfinance_mobile_money import services as mf_mm
        from addons.payments_links import services as links
        from addons.payments_links.models import LinkSending
        from modules.appointments.models import Appointment
        from modules.collections.models import Case, Reminder
        from modules.communication.models import Message
        from modules.contacts.models import Contact
        from modules.microfinance.models import Loan
        from modules.payments.models import Payment
        from omni.core.models import Entity

        ent = Entity.objects.get(pk=entity)
        root = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        if ent.enabled_modules:
            ent.enabled_modules = sorted(set(ent.enabled_modules) | set(ADDONS))
            ent.save(update_fields=["enabled_modules"])
        n = {"appointments": 0, "loans": 0, "reminders": 0, "tickets": 0, "links": 0}

        now = timezone.now()
        for i, a in enumerate(Appointment.objects.filter(entity=ent).select_related("contact", "service", "provider")):
            fake_phone(a.contact, i)
            if a.state in ("booked", "confirmed"):
                appt_sms.send(a, "confirmation")
                if a.start > now:
                    appt_sms.send(a, "reminder")
                n["appointments"] += 1

        for i, loan in enumerate(Loan.objects.filter(entity=ent, status="disbursed").select_related("member__contact")):
            fake_phone(loan.member.contact, 40 + i)
            try:
                mf_mm.request_link(loan)
                n["loans"] += 1
            except ValidationError as e:
                self.stdout.write(f"loan {loan.number}: {e}")

        for case in Case.objects.filter(entity=ent, status__in=("active", "promised")):
            contact = col_sms.contact_of(Reminder(entity=ent, case=case))
            if contact is None:                                    # demo receivables without a contact card
                contact = Contact.objects.create(entity=ent, name=case.partner_name, kind="company")
            fake_phone(contact, 60 + case.level + len(case.partner_name))
            r, _ = Reminder.objects.get_or_create(entity=ent, case=case, level=9, defaults={
                "channel": "sms", "date": timezone.localdate(), "amount": case.overdue or case.balance,
                "subject": "Rappel de paiement",
                "body": f"Bonjour {case.partner_name}, votre solde échu reste à régler."})
            col_sms.deliver(r)
            n["reminders"] += 1

        for msg in Message.objects.filter(entity=ent, direction="in").select_related("conversation__channel"):
            if hd_inbox.file_message(msg):
                n["tickets"] += 1

        for p in Payment.objects.filter(entity=ent, status="pending", direction="in", method__code="mobile_money",
                                        party__isnull=False).select_related("party")[:3]:
            fake_phone(p.party, 80 + p.pk)
            if LinkSending.objects.filter(payment=p).exists():
                continue
            try:
                links.send(actor=root, payment=p, channel="sms")
                n["links"] += 1
            except ValidationError as e:
                self.stdout.write(f"payment {p.number}: {e}")
        self.stdout.write(", ".join(f"{k}: {v}" for k, v in n.items()))
