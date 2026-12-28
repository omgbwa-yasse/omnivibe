"""Contact enrichment (no outside call: the data are typed or imported, then checked and normalised here).

RG01 — NIU (Cameroon tax number): one letter (M physical person, P legal person…) + 12 digits + one check letter,
       14 characters, stored upper case without spaces; RCCM: "CM-<CITY>-<YEAR>-<B|A|M…>-<NUMBER>", upper case
       (ex. RC/DLA/2019/B/1234 is normalised to CM-DLA-2019-B-1234). A bad format is refused with the expected one.
RG02 — the NIU is unique per entity among the profiles: a duplicate points to the existing contact (merge it).
RG03 — website and social links: https added when missing, the domain is derived from the website or, failing
       that, from the contact's professional e-mail (public mailboxes such as gmail.com are ignored).
RG04 — a company's profile is copied onto its people for the domain only, never the legal identifiers.
"""
from __future__ import annotations

import re

from django.db.models.signals import pre_save
from django.dispatch import receiver

from omni.sector import RuleError

from .models import Profile

PUBLIC = {"gmail.com", "yahoo.com", "yahoo.fr", "hotmail.com", "hotmail.fr", "outlook.com", "outlook.fr",
          "live.com", "icloud.com", "aol.com", "proton.me", "protonmail.com", "gmx.fr", "orange.fr", "camtel.cm"}
NIU = re.compile(r"^[A-Z]\d{12}[A-Z]$")
RCCM = re.compile(r"^(?:RC|CM)[-/ ]*([A-Z]{3})[-/ ]*(\d{4})[-/ ]*([A-Z])[-/ ]*(\d{1,7})$")


def norm_niu(v: str) -> str:
    v = re.sub(r"[\s.-]", "", v or "").upper()
    if v and not NIU.match(v):
        raise RuleError("RG01", "NIU expected: one letter, 12 digits, one letter (ex. M012345678901A).", "tax_id")
    return v


def norm_rccm(v: str) -> str:
    v = (v or "").strip().upper()
    if not v:
        return ""
    m = RCCM.match(v)
    if not m:
        raise RuleError("RG01", "RCCM expected like CM-DLA-2019-B-1234.", "trade_register")
    return "CM-{}-{}-{}-{}".format(*m.groups())


def norm_url(v: str) -> str:
    v = (v or "").strip()
    if v and not re.match(r"^https?://", v, re.I):
        v = "https://" + v
    return v


def domain_of(url: str = "", email: str = "") -> str:
    if url:
        host = re.sub(r"^https?://", "", url, flags=re.I).split("/")[0].lower()
        return host[4:] if host.startswith("www.") else host
    if email and "@" in email:
        d = email.rsplit("@", 1)[1].lower()
        return "" if d in PUBLIC else d
    return ""


@receiver(pre_save, sender=Profile)
def _normalise(sender, instance: Profile, **_):
    p = instance
    p.entity_id = p.contact.entity_id
    p.tax_id, p.trade_register = norm_niu(p.tax_id), norm_rccm(p.trade_register)
    for f in ("website", "linkedin", "facebook", "x", "instagram"):
        setattr(p, f, norm_url(getattr(p, f)))
    if p.whatsapp:
        p.whatsapp = re.sub(r"[^\d+]", "", p.whatsapp)
    if p.tax_id:
        dup = Profile.objects.filter(entity_id=p.entity_id, tax_id=p.tax_id).exclude(pk=p.pk).first()
        if dup:
            raise RuleError("RG02", f"This NIU is already used by « {dup.contact.name} »: merge the contacts.", "tax_id")
    p.domain = domain_of(p.website, p.contact.email)
    if not p.domain and p.contact.company_id:
        parent = Profile.objects.filter(contact_id=p.contact.company_id).first()
        p.domain = parent.domain if parent else ""
    p.checked = {"tax_id": bool(p.tax_id), "trade_register": bool(p.trade_register), "domain": bool(p.domain)}


def find_by_domain(entity_id: int, email: str):
    """The company a new e-mail address belongs to (same domain), if any."""
    d = domain_of(email=email)
    return Profile.objects.filter(entity_id=entity_id, domain=d, contact__kind="company").first() if d else None
