"""Add-on payments_links — RG01 only a pending incoming payment gets a link (the live link is reused); RG02 the
recipient defaults to the contact's phone (SMS, WhatsApp) or email, and can be typed; RG03 at most P03 sendings a day
per payment; RG04 each sending is traced, a provider failure is shown, never raised."""
from __future__ import annotations

from string import Formatter

from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.utils import timezone

from modules.payments.models import Payment
from omni.core.activation import is_enabled
from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting

from .models import LinkSending

NAME = "payments_links"
CHANNELS = ("sms", "whatsapp", "email")


def recipient(payment: Payment, channel: str) -> str:
    c = payment.party
    if c is None:
        return ""
    return (c.email if channel == "email" else c.phone) or ""


def render(template: str, values: dict) -> str:
    out = []
    for literal, field, _spec, _conv in Formatter().parse(template or ""):
        out.append(literal)
        if field is not None:
            out.append(str(values.get(field, "{" + field + "}")))
    return "".join(out)


def preview(*, actor, payment: Payment) -> dict:
    ensure_perm(actor, "payments.view_payment", entity_id=payment.entity_id)
    channel = str(get_setting(NAME, "default_channel", entity=payment.entity_id, user=actor) or "sms")
    return {"channel": channel, "to": {ch: recipient(payment, ch) for ch in CHANNELS},
            "sms_available": is_enabled("notifications_sms_whatsapp", payment.entity_id),
            "sent": [{"channel": s.channel, "to": s.to, "status": s.status, "error": s.error,
                      "at": s.created_at.isoformat()} for s in LinkSending.objects.filter(payment=payment)[:10]]}


def send(*, actor, payment: Payment, channel: str, to: str = "") -> LinkSending:
    from addons.payments_mobile_money import services as mm

    ensure_perm(actor, "payments.add_payment", entity_id=payment.entity_id)
    eid = payment.entity_id
    if channel not in CHANNELS:
        raise ValidationError({"channel": ["Canal inconnu."]})
    to = (to or recipient(payment, channel)).strip()
    if not to:
        raise ValidationError({"to": ["Aucun numéro ou e-mail sur la fiche du client : saisissez-le."]})
    if channel == "email":
        validate_email(to)
    elif not is_enabled("notifications_sms_whatsapp", eid):
        raise ValidationError({"channel": ["Installez l'add-on SMS et WhatsApp pour envoyer par téléphone."]})
    today = timezone.localdate()
    limit = int(get_setting(NAME, "max_per_day", entity=eid))
    if LinkSending.objects.filter(payment=payment, created_at__date=today).count() >= limit:         # RG03
        raise ValidationError({"payment": [f"Déjà {limit} envois aujourd'hui pour ce paiement."]})
    req = mm.create_link(actor=actor, payment=payment)                                            # RG01
    body = render(str(get_setting(NAME, "text", entity=eid)), {
        "entity": payment.entity.name, "amount": f"{payment.amount:,.0f} {payment.currency}".replace(",", " "),
        "label": payment.label or payment.number, "link": mm.web_url(req),
        "expires": timezone.localtime(req.expires_at).strftime("%d/%m/%Y %H:%M")})
    row = LinkSending(entity_id=eid, payment=payment, channel=channel, to=to, body=body, sent_by=actor)
    if channel == "email":
        try:
            send_mail(subject=f"Paiement {payment.number}", message=body, from_email=None, recipient_list=[to])
        except Exception as e:  # noqa: BLE001 — RG04
            row.status, row.error = "failed", str(e)[:255]
    else:
        from addons.notifications_sms_whatsapp import services as sms

        msg = sms.send(entity_id=eid, phone=to, body=body, channel=channel, source="payments", actor=actor)
        row.to, row.status, row.error = msg.phone, msg.status, msg.error[:255]
    row.save()
    return row
