"""RG01 — an answer of a form whose destination is « crm » (or any website answer with P01) creates a lead
through the CRM's public interface `create_lead` (scored, assigned, checked for duplicates). The source is the
form's « target reference » (CRM source code), else « web ». Fields come from each field's « maps to »."""

import logging
from decimal import Decimal, InvalidOperation

from omni.core.settings import get_setting
from omni.events import bus

log = logging.getLogger(__name__)
MAP = {
    "name": "contact_name",
    "email": "email",
    "phone": "phone",
    "company": "company_name",
    "job_title": "job_title",
    "city": "city",
    "website": "website",
    "notes": "description",
    "expected_revenue": "expected_revenue",
    "country": "country",
}


def on_received(event: str, payload: dict) -> None:
    from modules.forms.models import Submission
    from modules.forms.services import link, mapped

    sub = Submission.objects.select_related("form").get(pk=payload["id"])
    wanted = payload.get("target") == "crm" or (
        sub.source == "website" and get_setting("website_crm", "all_website_answers", entity=sub.entity_id)
    )
    if not wanted or sub.linked_ref.startswith("crm/"):
        return
    from modules.website.addons import addon_on
    from modules.website.blocks import current_site

    site = current_site.get()
    if site is not None and not addon_on("website_crm", site):       # off for the site the answer comes from
        return
    from modules.crm.services import create_lead

    m = mapped(sub)
    fields = {MAP[k]: str(v)[:200] for k, v in m.items() if k in MAP and k != "expected_revenue"}
    if m.get("expected_revenue"):
        try:
            fields["expected_revenue"] = Decimal(str(m["expected_revenue"]))
        except InvalidOperation:
            pass
    if "description" not in fields:
        fields["description"] = "\n".join(
            f"{f.label} : {sub.data.get(f.key)}"
            for f in sub.form.fields.all()
            if sub.data.get(f.key) not in (None, "", [])
        )[:4000]
    who = fields.get("company_name") or fields.get("contact_name") or fields.get("email") or sub.number
    lead = create_lead(
        entity_id=sub.entity_id,
        title=f"{sub.form.name} — {who}",
        source_code=sub.form.target_ref or "web",
        consent=sub.consent,
        **fields,
    )
    link(sub, f"crm/leads/{lead.pk}")


def register() -> None:
    def safe(event, payload):
        try:
            on_received(event, payload)
        except Exception:  # noqa: BLE001
            log.exception("website_crm failed for %s", payload.get("id"))

    bus.subscribe("forms.submission.received", safe)
