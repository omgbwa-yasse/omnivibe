"""Lead enrichment (no outside call: what the entity already knows is reused).

RG01 — at each save of a lead, its company is looked for with the CRM's own rule (`account_for_email`: domain of
       the e-mail, never a public webmail), then by the company name among the company contacts.
RG02 — only empty fields of the lead are filled (company, website, city, country); nothing typed is overwritten;
       each filled field is recorded with its source.
RG03 — when the add-on contacts_enrichment is open, the company's NIU, RCCM and website come from its profile.
RG04 — the international form of the phone is suggested to the international form (+237 by default, P01) when it has 9 local digits.
"""
from __future__ import annotations

import re

from django.apps import apps
from django.db.models.signals import post_save
from django.dispatch import receiver

from omni.core.settings import get_setting

from .models import Enrichment


def _prefix(entity_id) -> str:
    try:
        return str(get_setting("crm_enrichment", "phone_prefix", entity=entity_id) or "+237")
    except Exception:  # noqa: BLE001
        return "+237"


def norm_phone(phone: str, prefix: str = "+237") -> str:
    digits = re.sub(r"\D", "", phone or "")
    if not digits:
        return phone
    if (phone or "").strip().startswith("+"):
        return "+" + digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if len(digits) == 9:
        return prefix + digits
    return phone


def enrich(lead) -> Enrichment:
    from modules.contacts.models import Contact
    from modules.crm import services as crm
    account = crm.account_for_email(lead.entity_id, lead.email) if lead.email else None
    source = "domaine du courriel"
    if account is None and lead.company_name:
        account = Contact.objects.filter(entity_id=lead.entity_id, kind="company", archived_at__isnull=True,
                                         name__iexact=lead.company_name.strip()).first()
        source = "nom de la société"
    e, _c = Enrichment.objects.get_or_create(lead=lead, defaults={"entity_id": lead.entity_id})
    changes, filled = {}, dict(e.filled)
    profile = None
    if account is not None:
        e.account = account
        if apps.is_installed("addons.contacts_enrichment"):
            from addons.contacts_enrichment.models import Profile
            profile = Profile.objects.filter(contact=account).first()
        for field, value in (("company_name", account.name), ("city", account.city), ("country", account.country),
                             ("website", profile.website if profile else "")):
            if value and not getattr(lead, field):
                changes[field] = value[:200]
                filled[field] = source if field != "website" else "fiche enrichie du contact"
    if profile:
        e.domain, e.tax_id, e.trade_register = profile.domain, profile.tax_id, profile.trade_register
    elif lead.email:
        e.domain = crm.email_domain(lead.email)
    if lead.phone:
        p = norm_phone(lead.phone, _prefix(lead.entity_id))
        if p != lead.phone:
            # The entered phone is never rewritten (native duplicate detection and merge rely on it):
            # the international form is only suggested on the enrichment record.
            filled["phone"] = f"suggestion : {p}"
    if changes:
        type(lead).objects.filter(pk=lead.pk).update(**changes)
        for k, v in changes.items():
            setattr(lead, k, v)
    e.filled = filled
    e.save()
    return e


@receiver(post_save, sender="omni_crm.Lead")
def _on_lead(sender, instance, **_):
    from omni.core.activation import is_enabled
    if is_enabled("crm_enrichment", instance.entity_id):
        enrich(instance)
