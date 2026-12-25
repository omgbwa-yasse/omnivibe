"""Rules of module 24 Marketing (RG01–RG20, docs/02-fonctionnalites.md §2.4).

Sending goes through Django mail (email) and the SMS/WhatsApp add-on when it is installed. Public tracking
(open pixel, click redirect, unsubscribe) is served by urls.py without an account, through `track_*`."""

from __future__ import annotations

import datetime as dt
import html
import re
from decimal import Decimal

from django.apps import apps
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

from .models import (
    Campaign,
    CampaignCost,
    CampaignRecipient,
    ContentItem,
    MailingList,
    MessageTemplate,
    Segment,
    Subscription,
    Suppression,
    TrackedLink,
)

M = "marketing"
HUNDRED = Decimal("100")
VAR = re.compile(r"\{\{\s*(\w+)\s*\}\}")
LINK = re.compile(r"""href=["'](https?://[^"']+)["']""")
SMS_ADDON = "addons.notifications_sms_whatsapp"

CONTACT_FIELDS = {"kind", "city", "country", "tag", "company", "has_email", "has_phone", "created_after", "name"}
LEAD_FIELDS = {"rating", "status", "source", "city", "country", "campaign", "score_gte", "has_email", "has_phone",
               "team", "created_after"}
OPS = {"equals", "contains", "in", "is_true", "is_false"}


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def public_url(path: str) -> str:
    base = str(getattr(settings, "OMNI_PUBLIC_API_URL", "") or "http://localhost:8000/api/v1").rstrip("/")
    return f"{base}/{path.lstrip('/')}"


# ── Segments (F03, RG02) ──────────────────────────────────────────────────────────────────────


def validate_segment(seg: Segment) -> None:
    """RG02 — Every rule names a known field and operator for its base."""
    allowed = CONTACT_FIELDS if seg.base == "contacts" else LEAD_FIELDS
    require(isinstance(seg.rules, list), "RG02", _("Rules are a list."), "rules")
    for r in seg.rules:
        require(isinstance(r, dict) and r.get("field") in allowed, "RG02",
                _("Unknown field: %s. Allowed: %s") % (r.get("field") if isinstance(r, dict) else r,
                                                       ", ".join(sorted(allowed))), "rules")
        require(r.get("op", "equals") in OPS, "RG02", _("Unknown operator: %s") % r.get("op"), "rules")


def _cond(rule: dict, base: str) -> Q:
    field, op, value = rule["field"], rule.get("op", "equals"), rule.get("value", "")
    values = value if isinstance(value, list) else [v.strip() for v in str(value).split(",") if v.strip()]
    text = str(value or "").strip()
    if field in ("has_email", "has_phone"):
        q = ~Q(**{field.removeprefix("has_"): ""})
        return ~q if op == "is_false" else q
    if field == "created_after":
        return Q(created_at__date__gte=text)
    if base == "contacts":
        column = {"tag": "tags", "company": "company__name"}.get(field, field)
        if field == "tag":
            return Q(tags__icontains=f'"{text}"') if op != "in" else Q(
                *[Q(tags__icontains=f'"{v}"') for v in values], _connector=Q.OR)
    else:
        if field == "score_gte":
            return Q(score__gte=int(text or 0))
        column = {"source": "source__code", "campaign": "campaign_ref", "team": "team__code"}.get(field, field)
    if op == "in":
        return Q(**{f"{column}__in": values})
    if op == "contains":
        return Q(**{f"{column}__icontains": text})
    return Q(**{f"{column}__iexact": text})


def segment_queryset(seg: Segment):
    """RG02 — People matching all the rules (archived and merged people excluded)."""
    if seg.base == "leads":
        from modules.crm.models import Lead

        qs = Lead.objects.filter(entity_id=seg.entity_id, archived_at__isnull=True)
    else:
        from modules.contacts.models import Contact

        qs = Contact.objects.filter(entity_id=seg.entity_id, archived_at__isnull=True)
    for rule in seg.rules or []:
        qs = qs.filter(_cond(rule, seg.base))
    return qs


def count_segment(seg: Segment, actor, data) -> dict:
    """F03 — Count the people of the segment now (reachable by email / phone)."""
    qs = segment_queryset(seg)
    n = qs.count()
    Segment.objects.filter(pk=seg.pk).update(last_count=n)
    return {"count": n, "with_email": qs.exclude(email="").count(), "with_phone": qs.exclude(phone="").count()}


# ── Consent and suppression (F02, RG03–RG05) ──────────────────────────────────────────────────


def is_suppressed(entity_id: int, address: str) -> bool:
    if "@" in address:
        return Suppression.objects.filter(entity_id=entity_id, email__iexact=address).exists()
    digits = _digits(address)[-9:]
    return bool(digits) and any(_digits(p).endswith(digits) for p in Suppression.objects.filter(
        entity_id=entity_id).exclude(phone="").values_list("phone", flat=True))


def validate_subscription(sub: Subscription) -> None:
    """RG03 — A subscription has an address; consent is stamped when it is created."""
    require(bool(sub.email or sub.phone), "RG03", _("Give an email or a phone number."), "email")
    sub.email = (sub.email or "").strip().lower()
    if sub.contact_id and not sub.email:
        sub.email = sub.contact.email
    if sub.contact_id and not sub.phone:
        sub.phone = sub.contact.phone
    if not sub.name and sub.contact_id:
        sub.name = sub.contact.name
    if not sub.consent_at:
        sub.consent_at = timezone.now()
    dup = Subscription.objects.filter(entity_id=sub.entity_id, mailing_list_id=sub.mailing_list_id)
    if sub.pk:
        dup = dup.exclude(pk=sub.pk)
    if sub.email:
        require(not dup.filter(email__iexact=sub.email).exists(), "RG03", _("Already subscribed to this list."),
                "email")


@transaction.atomic
def unsubscribe(*, token: str, everything: bool = False) -> dict:
    """RG05 — One click unsubscribes (no account, no question). From a campaign the recipient leaves the
    campaign's list (or every list); `everything` also adds the address to the suppression list."""
    rec = CampaignRecipient.objects.filter(token=token).select_related("campaign").first()
    sub = Subscription.objects.filter(token=token).first()
    if rec is None and sub is None:
        raise Subscription.DoesNotExist
    entity_id = rec.entity_id if rec else sub.entity_id
    address = rec.address if rec else (sub.email or sub.phone)
    now = timezone.now()
    subs = Subscription.objects.filter(entity_id=entity_id, status="subscribed")
    subs = subs.filter(Q(email__iexact=address) | Q(phone=address)) if address else subs.none()
    if rec and rec.campaign.mailing_list_id and not everything:
        subs = subs.filter(mailing_list_id=rec.campaign.mailing_list_id)
    elif sub and not everything:
        subs = subs.filter(pk=sub.pk)
    n = subs.update(status="unsubscribed", unsubscribed_at=now)
    if everything or (rec and not rec.campaign.mailing_list_id):
        key = {"email": address} if "@" in address else {"phone": address}
        Suppression.objects.get_or_create(entity_id=entity_id, reason="unsubscribe", **key)
    if rec and not rec.unsubscribed_at:
        CampaignRecipient.objects.filter(pk=rec.pk).update(unsubscribed_at=now)
        Campaign.objects.filter(pk=rec.campaign_id).update(unsubscribed_count=F("unsubscribed_count") + 1)
        emit("marketing.recipient.unsubscribed", {"id": rec.pk, "entity_id": entity_id,
                                                  "campaign_id": rec.campaign_id})
    return {"lists_left": n, "suppressed": everything or bool(rec and not rec.campaign.mailing_list_id)}


def add_suppression(sub: Subscription, actor, data) -> Subscription:
    """F02 — Put the subscriber on the do-not-contact list (complaint, request by phone)."""
    key = {"email": sub.email} if sub.email else {"phone": sub.phone}
    Suppression.objects.get_or_create(entity_id=sub.entity_id, reason=data.get("reason") or "manual", **key)
    Subscription.objects.filter(entity_id=sub.entity_id).filter(
        Q(email__iexact=sub.email) if sub.email else Q(phone=sub.phone)).update(
        status="unsubscribed", unsubscribed_at=timezone.now())
    sub.refresh_from_db()
    return sub


# ── Campaigns (F04–F09) ───────────────────────────────────────────────────────────────────────


def validate_campaign(c: Campaign) -> None:
    """RG06 — An audience; the content of the channel; a valid A/B test and schedule."""
    if c.template_id:
        require(c.template.channel == c.channel, "RG06", _("The template is for another channel."), "template")
        c.subject = c.subject or c.template.subject
        c.body = c.body or c.template.body
    require(0 < c.ab_split < 100 or not c.ab_test, "RG08", _("The B share is between 1 and 99 %."), "ab_split")
    if not c.code:
        from django.utils.text import slugify

        c.code = slugify(c.name or "")[:50] or "campagne"
    if c.segment_id:
        require(c.segment.base in ("contacts", "leads"), "RG02", _("Unknown segment."), "segment")


def check_ready(c: Campaign) -> None:
    require(bool(c.segment_id or c.mailing_list_id), "RG06", _("Choose a segment or a list."), "segment")
    require(bool((c.body or "").strip()), "RG06", _("Write the message."), "body")
    if c.channel == "email":
        require(bool((c.subject or "").strip()), "RG06", _("An email needs a subject."), "subject")
    else:
        limit = int(_p("sms.max_length", c.entity_id))
        require(len(c.body) <= limit, "RG07", _("Message too long for %(ch)s: %(n)s / %(max)s characters.") % {
            "ch": c.channel, "n": len(c.body), "max": limit}, "body")
        require(apps.is_installed(SMS_ADDON), "RG07",
                _("Install the SMS and WhatsApp add-on to send this channel."), "channel")
    if c.ab_test:
        require(bool(c.body_b or c.subject_b), "RG08", _("Write version B (subject or message)."), "body_b")


def guard_submit(c: Campaign, actor, data) -> None:
    check_ready(c)


def guard_approve(c: Campaign, actor, data) -> None:
    """RG09 — Four-eyes: the approver is not the author (P02)."""
    if _p("approval.four_eyes", c.entity_id):
        require(c.created_by_id != actor.id and c.owner_id != actor.id, "RG09",
                _("Someone else than the author approves the campaign."))
    c.approved_by = actor


def guard_schedule(c: Campaign, actor, data) -> None:
    """RG10 — Approval first when P01; a send date in the future."""
    check_ready(c)
    if _p("approval.required", c.entity_id):
        require(c.status == "approved", "RG10", _("This campaign must be approved first."))
    if data.get("scheduled_at"):
        c.scheduled_at = dt.datetime.fromisoformat(str(data["scheduled_at"]).replace("Z", "+00:00"))
        if timezone.is_naive(c.scheduled_at):
            c.scheduled_at = timezone.make_aware(c.scheduled_at)
    require(c.scheduled_at is not None and c.scheduled_at > timezone.now(), "RG10",
            _("Choose a send date in the future."), "scheduled_at")


def guard_send(c: Campaign, actor, data) -> None:
    check_ready(c)
    if _p("approval.required", c.entity_id):
        require(c.status in ("approved", "scheduled"), "RG10", _("This campaign must be approved first."))


def _address(person, channel: str) -> str:
    return (person.email or "").strip().lower() if channel == "email" else (person.phone or "").strip()


def audience(c: Campaign) -> list[dict]:
    """RG03, RG04, RG11 — People of the segment and / or the list, one per address, with consent (P03), not
    suppressed, not over the frequency cap (P04), within the quota (P05)."""
    channel, eid = c.channel, c.entity_id
    require_consent = bool(_p("audience.require_consent", eid))
    subs = Subscription.objects.filter(entity_id=eid, status="subscribed", archived_at__isnull=True)
    if c.mailing_list_id:
        subs = subs.filter(mailing_list_id=c.mailing_list_id)
    consented = {(s.email or "").lower() if channel == "email" else _digits(s.phone)[-9:]: s for s in subs}
    people: list[dict] = []
    if c.segment_id:
        is_lead = c.segment.base == "leads"
        for p in segment_queryset(c.segment):
            addr = _address(p, channel)
            key = addr.lower() if channel == "email" else _digits(addr)[-9:]
            sub = consented.get(key)
            if require_consent and not sub and not (is_lead and p.consent):
                continue
            people.append({"address": addr, "name": getattr(p, "contact_name", "") or getattr(p, "name", ""),
                           "lead": p if is_lead else None, "contact": None if is_lead else p, "subscription": sub,
                           "company": getattr(p, "company_name", "") or (p.company.name if getattr(
                               p, "company_id", None) else "")})
    else:
        for sub in consented.values():
            people.append({"address": sub.email if channel == "email" else sub.phone, "name": sub.name,
                           "contact": sub.contact, "lead": sub.lead, "subscription": sub, "company": ""})
    cap, since = int(_p("audience.max_per_week", eid)), timezone.now() - dt.timedelta(days=7)
    seen, out = set(), []
    for person in people:
        addr = person["address"]
        key = addr.lower() if "@" in addr else _digits(addr)[-9:]
        if not addr or key in seen or (channel == "email" and "@" not in addr) or is_suppressed(eid, addr):
            continue
        if cap and CampaignRecipient.objects.filter(entity_id=eid, address__iexact=addr, state="sent",
                                                    sent_at__gte=since).count() >= cap:
            continue
        seen.add(key)
        out.append(person)
    quota = int(_p("audience.max_recipients", eid))
    return out[:quota] if quota else out


def preview_audience(c: Campaign, actor, data) -> dict:
    people = audience(c)
    return {"count": len(people), "sample": [p["address"] for p in people[:10]]}


def render(text: str, rec: CampaignRecipient, person: dict | None = None) -> str:
    """RG12 — Variables of the message, unknown ones left empty."""
    name = rec.name or ""
    values = {"name": name, "first_name": name.split(" ")[0] if name else "",
              "company": (person or {}).get("company", ""), "entity": str(rec.campaign.entity),
              "unsubscribe_url": public_url(f"marketing/u/{rec.token}")}
    return VAR.sub(lambda m: values.get(m.group(1), ""), text or "")


def _html(body: str, rec: CampaignRecipient) -> str:
    """Email body: links rewritten for click tracking, open pixel, unsubscribe link always present (RG13)."""
    content = body if "<" in body else "<p>" + html.escape(body).replace("\n\n", "</p><p>").replace(
        "\n", "<br>") + "</p>"
    if _p("tracking.links", rec.entity_id):
        def swap(m):
            link, _ = TrackedLink.objects.get_or_create(entity_id=rec.entity_id, campaign_id=rec.campaign_id,
                                                        url=m.group(1)[:500])
            return f'href="{public_url(f"marketing/t/c/{rec.token}/{link.pk}")}"'
        content = LINK.sub(swap, content)
    unsub = public_url(f"marketing/u/{rec.token}")
    if unsub not in content:
        content += (f'<p style="font-size:12px;color:#666">{html.escape(_("To stop receiving these messages:"))} '
                    f'<a href="{unsub}">{html.escape(_("unsubscribe"))}</a></p>')
    if _p("tracking.opens", rec.entity_id):
        content += f'<img src="{public_url(f"marketing/t/o/{rec.token}.gif")}" width="1" height="1" alt="">'
    return content


def _deliver(rec: CampaignRecipient, person: dict) -> None:
    c = rec.campaign
    body = c.body_b if rec.variant == "B" and c.body_b else c.body
    subject = c.subject_b if rec.variant == "B" and c.subject_b else c.subject
    text = render(body, rec, person)
    try:
        if c.channel == "email":
            sender = f"{c.sender_name} <{settings.DEFAULT_FROM_EMAIL}>" if c.sender_name else None
            msg = EmailMultiAlternatives(subject=render(subject, rec, person), body=re.sub(r"<[^>]+>", "", text),
                                         from_email=sender, to=[rec.address],
                                         reply_to=[c.reply_to] if c.reply_to else None,
                                         headers={"List-Unsubscribe": f"<{public_url(f'marketing/u/{rec.token}')}>"})
            msg.attach_alternative(_html(text, rec), "text/html")
            msg.send()
        else:
            from addons.notifications_sms_whatsapp import services as sms

            out = sms.send(entity_id=c.entity_id, phone=rec.address, body=text, channel=c.channel,
                           source=f"marketing:{c.number}")
            if out.status == "failed":
                raise RuntimeError(out.error)
        rec.state, rec.sent_at = "sent", timezone.now()
    except Exception as e:                                        # noqa: BLE001 — one failure never stops a campaign
        rec.state, rec.error = "failed", str(e)[:255]
    rec.save(update_fields=["state", "sent_at", "error", "updated_at"])


def effect_send(c: Campaign, actor, data) -> None:
    """F07 / RG11 — Build the recipients now, split A/B, send one by one, count."""
    people = audience(c)
    require(bool(people), "RG11", _("Nobody can receive this campaign (consent, suppression, address)."))
    every = round(100 / c.ab_split) if c.ab_test and c.ab_split else 0
    for i, person in enumerate(people):
        rec, _created = CampaignRecipient.objects.get_or_create(
            entity_id=c.entity_id, campaign=c, address=person["address"][:200], defaults={
                "name": (person["name"] or "")[:150], "contact": person["contact"], "lead": person["lead"],
                "subscription": person["subscription"],
                "variant": "B" if every and i % every == every - 1 else "A"})
        if rec.state == "queued":
            rec.campaign = c
            _deliver(rec, person)
    c.sent_at = timezone.now()
    refresh_stats(c)


def refresh_stats(c: Campaign) -> Campaign:
    """R01 — Counters of the campaign from its recipients; revenue of the won CRM deals with its code (RG15)."""
    recs = CampaignRecipient.objects.filter(campaign_id=c.pk)
    c.recipients_count = recs.count()
    c.sent_count = recs.filter(state="sent").count()
    c.failed_count = recs.filter(state__in=("failed", "bounced")).count()
    c.opened_count = recs.exclude(opened_at=None).count()
    c.clicked_count = recs.exclude(clicked_at=None).count()
    c.unsubscribed_count = recs.exclude(unsubscribed_at=None).count()
    c.cost = CampaignCost.objects.filter(campaign_id=c.pk, archived_at__isnull=True).aggregate(
        s=Sum("amount"))["s"] or Decimal("0")
    if apps.is_installed("modules.crm") and c.code:
        from modules.crm.models import Lead, Opportunity

        c.leads_count = Lead.objects.filter(entity_id=c.entity_id, campaign_ref=c.code).count()
        c.revenue = Opportunity.objects.filter(entity_id=c.entity_id, campaign_ref=c.code, status="won").aggregate(
            s=Sum("amount"))["s"] or Decimal("0")
    if c.pk and not c._state.adding:
        Campaign.objects.filter(pk=c.pk).update(
            recipients_count=c.recipients_count, sent_count=c.sent_count, failed_count=c.failed_count,
            opened_count=c.opened_count, clicked_count=c.clicked_count, unsubscribed_count=c.unsubscribed_count,
            cost=c.cost, leads_count=c.leads_count, revenue=c.revenue)
    return c


def stats(c: Campaign, actor, data) -> dict:
    """R01 — Rates of the campaign and of each A/B version; ROI = (revenue − cost) / cost."""
    refresh_stats(c)

    def rates(qs):
        sent = qs.filter(state="sent").count()
        opened, clicked = qs.exclude(opened_at=None).count(), qs.exclude(clicked_at=None).count()
        return {"sent": sent, "opened": opened, "clicked": clicked,
                "open_rate": round(opened * 100 / sent, 1) if sent else 0.0,
                "click_rate": round(clicked * 100 / sent, 1) if sent else 0.0}

    recs = CampaignRecipient.objects.filter(campaign_id=c.pk)
    out = {**rates(recs), "unsubscribed": c.unsubscribed_count, "failed": c.failed_count, "leads": c.leads_count,
           "revenue": c.revenue, "cost": c.cost,
           "roi": round(float((c.revenue - c.cost) * 100 / c.cost), 1) if c.cost else None,
           "links": list(TrackedLink.objects.filter(campaign_id=c.pk).order_by("-clicks").values("url", "clicks"))}
    if c.ab_test:
        out["versions"] = {v: rates(recs.filter(variant=v)) for v in ("A", "B")}
    return out


def pick_winner(c: Campaign, actor, data) -> Campaign:
    """RG08 — Winning version by the metric of P06 (opens or clicks); ties go to A."""
    require(c.ab_test and c.status == "sent", "RG08", _("Only a sent A/B campaign has a winner."))
    metric = "clicked_at" if _p("ab.metric", c.entity_id) == "clicks" else "opened_at"
    score = {v: CampaignRecipient.objects.filter(campaign=c, variant=v).exclude(**{metric: None}).count() /
             max(1, CampaignRecipient.objects.filter(campaign=c, variant=v, state="sent").count())
             for v in ("A", "B")}
    c.ab_winner = "B" if score["B"] > score["A"] else "A"
    Campaign.objects.filter(pk=c.pk).update(ab_winner=c.ab_winner)
    return c


def duplicate(c: Campaign, actor, data) -> Campaign:
    """S03 — A new draft with the same audience and content (the winning version when there is one)."""
    from omni.vertical import assign_number

    copy = Campaign(entity_id=c.entity_id, name=f"{c.name} (copie)", objective=c.objective, channel=c.channel,
                    segment=c.segment, mailing_list=c.mailing_list, template=c.template,
                    subject=c.subject_b if c.ab_winner == "B" else c.subject,
                    body=c.body_b if c.ab_winner == "B" and c.body_b else c.body, sender_name=c.sender_name,
                    reply_to=c.reply_to, owner=actor, created_by=actor)
    validate_campaign(copy)
    assign_number(copy, module=M, setting="numbering.campaign_pattern", name="campaign")
    copy.save()
    return copy


def send_due(now: dt.datetime | None = None) -> int:
    """Scheduled task marketing_send: scheduled campaigns whose time has come."""
    from .workflows import campaign_flow

    now, n = now or timezone.now(), 0
    for c in Campaign.objects.filter(status="scheduled", scheduled_at__lte=now, archived_at__isnull=True):
        actor = c.approved_by or c.owner or c.created_by
        try:
            ensure_perm(actor, f"{M}.send_campaign", entity_id=c.entity_id)
            campaign_flow.run(c, "send", actor=actor)
            n += 1
        except Exception:                                         # noqa: BLE001 — keep the others going
            Campaign.objects.filter(pk=c.pk).update(status_reason=_("Automatic sending failed: check the rights."))
    return n


# ── Public tracking (RG14) ────────────────────────────────────────────────────────────────────


def track_open(token: str) -> None:
    rec = CampaignRecipient.objects.filter(token=token).first()
    if rec is None:
        return
    now = timezone.now()
    first = rec.opened_at is None
    CampaignRecipient.objects.filter(pk=rec.pk).update(open_count=F("open_count") + 1,
                                                       opened_at=rec.opened_at or now)
    if first:
        Campaign.objects.filter(pk=rec.campaign_id).update(opened_count=F("opened_count") + 1)


def track_click(token: str, link_id: int) -> str:
    """RG14 — Count the click (a click is also an open) and, when P07, create a CRM lead for a first click of
    someone who is not yet a lead (interface crm.services.create_lead)."""
    rec = CampaignRecipient.objects.select_related("campaign").filter(token=token).first()
    link = TrackedLink.objects.filter(pk=link_id).first()
    if rec is None or link is None or link.campaign_id != rec.campaign_id:
        return ""
    now = timezone.now()
    first_click, first_open = rec.clicked_at is None, rec.opened_at is None
    CampaignRecipient.objects.filter(pk=rec.pk).update(click_count=F("click_count") + 1,
                                                       clicked_at=rec.clicked_at or now,
                                                       opened_at=rec.opened_at or now)
    TrackedLink.objects.filter(pk=link.pk).update(clicks=F("clicks") + 1)
    updates = {"clicked_count": F("clicked_count") + 1} if first_click else {}
    if first_open:
        updates["opened_count"] = F("opened_count") + 1
    if updates:
        Campaign.objects.filter(pk=rec.campaign_id).update(**updates)
    if first_click and not rec.lead_id and _p("leads.on_click", rec.entity_id) and apps.is_installed("modules.crm"):
        from modules.crm import services as crm

        c = rec.campaign
        email = rec.address if "@" in rec.address else ""
        lead = crm.create_lead(entity_id=rec.entity_id, title=_("%(campaign)s — %(who)s") % {
            "campaign": c.name, "who": rec.name or rec.address}, source_code="campaign", campaign_ref=c.code,
            contact_name=rec.name, email=email, phone="" if email else rec.address,
            company_name=rec.contact.company.name if rec.contact_id and rec.contact.company_id else "",
            consent=True)
        CampaignRecipient.objects.filter(pk=rec.pk).update(created_lead=lead)
        Campaign.objects.filter(pk=rec.campaign_id).update(leads_count=F("leads_count") + 1)
        emit("marketing.lead.generated", {"id": rec.pk, "entity_id": rec.entity_id, "lead_id": lead.pk,
                                          "campaign_id": rec.campaign_id})
    return link.url


def mark_bounced(rec: CampaignRecipient, actor, data) -> CampaignRecipient:
    """F09 — Hard bounce reported by the mail server: the address is suppressed (RG04)."""
    rec.state, rec.error = "bounced", (data.get("error") or rec.error or "")[:255]
    rec.save(update_fields=["state", "error", "updated_at"])
    key = {"email": rec.address} if "@" in rec.address else {"phone": rec.address}
    Suppression.objects.get_or_create(entity_id=rec.entity_id, reason="bounce", **key)
    Subscription.objects.filter(entity_id=rec.entity_id).filter(
        Q(email__iexact=rec.address) | Q(phone=rec.address)).update(status="bounced")
    refresh_stats(rec.campaign)
    return rec


# ── Content calendar (F12, RG16–RG18) ─────────────────────────────────────────────────────────


def validate_content(item: ContentItem) -> None:
    limits = {"x": 280, "sms": int(_p("sms.max_length", item.entity_id))}
    if item.channel in limits:
        require(len(item.body or "") <= limits[item.channel], "RG16",
                _("Text too long for this channel (%s characters max).") % limits[item.channel], "body")
    if not item.author_id:
        item.author_id = item.created_by_id


def guard_content_approve(item: ContentItem, actor, data) -> None:
    """RG17 — The reviewer is not the author (P02)."""
    if _p("approval.four_eyes", item.entity_id):
        require(item.author_id != actor.id, "RG17", _("Someone else than the author approves the content."))
    require(bool((item.body or "").strip() or item.asset_url), "RG17", _("Add the text or the visual."))
    item.reviewer = actor


def guard_publish(item: ContentItem, actor, data) -> None:
    """RG18 — Published content keeps its link and its date."""
    if _p("approval.content_required", item.entity_id):
        require(item.status == "approved", "RG18", _("This content must be approved first."))
    item.published_url = (data.get("published_url") or item.published_url or "")[:500]
    item.publish_on = item.publish_on or timezone.localdate()


def record_results(item: ContentItem, actor, data) -> ContentItem:
    """F12 — Reach and engagements read on the network after publication."""
    require(item.status == "published", "RG18", _("Only published content has results."))
    item.reach = int(data.get("reach") or item.reach)
    item.engagements = int(data.get("engagements") or item.engagements)
    item.save(update_fields=["reach", "engagements", "updated_at"])
    return item


def calendar(entity_id: int, start: dt.date, days: int = 42) -> list[dict]:
    """F12 — Contents and campaigns between `start` and `start + days`."""
    end = start + dt.timedelta(days=days)
    rows = [{"kind": "content", "id": i.pk, "title": i.title, "channel": i.channel, "date": i.publish_on,
             "time": i.publish_time, "status": i.status, "campaign_id": i.campaign_id}
            for i in ContentItem.objects.filter(entity_id=entity_id, publish_on__gte=start, publish_on__lt=end,
                                                archived_at__isnull=True)]
    for c in Campaign.objects.filter(entity_id=entity_id, archived_at__isnull=True).filter(
            Q(scheduled_at__date__gte=start, scheduled_at__date__lt=end) | Q(sent_at__date__gte=start,
                                                                            sent_at__date__lt=end)):
        when = c.sent_at or c.scheduled_at
        rows.append({"kind": "campaign", "id": c.pk, "title": c.name, "channel": c.channel,
                     "date": timezone.localtime(when).date(), "time": timezone.localtime(when).time(),
                     "status": c.status, "campaign_id": c.pk})
    return sorted(rows, key=lambda r: (r["date"], str(r["time"] or "")))


def template_preview(t: MessageTemplate, actor, data) -> dict:
    sample = {"name": "Awa Ndiaye", "first_name": "Awa", "company": "Exemple SA", "entity": str(t.entity),
              "unsubscribe_url": public_url("marketing/u/exemple")}
    return {"subject": VAR.sub(lambda m: sample.get(m.group(1), ""), t.subject or ""),
            "body": VAR.sub(lambda m: sample.get(m.group(1), ""), t.body or ""), "length": len(t.body or "")}


def subscribe(*, list_code: str, entity_id: int, email: str = "", phone: str = "", name: str = "",
              source: str = "form") -> Subscription:
    """Interface — Subscribe someone (forms, 73 Communication). Re-subscribing an unsubscribed address
    reactivates it with a new consent date."""
    lst = MailingList.objects.get(entity_id=entity_id, code=list_code, is_active=True)
    existing = Subscription.objects.filter(entity_id=entity_id, mailing_list=lst).filter(
        Q(email__iexact=email) if email else Q(phone=phone)).first()
    if existing:
        if existing.status != "subscribed":
            existing.status, existing.consent_at, existing.unsubscribed_at = "subscribed", timezone.now(), None
            existing.save(update_fields=["status", "consent_at", "unsubscribed_at", "updated_at"])
        return existing
    sub = Subscription(entity_id=entity_id, mailing_list=lst, email=email, phone=phone, name=name, source=source)
    validate_subscription(sub)
    sub.save()
    return sub


def daily(entity_id: int) -> dict:
    return {"stats": sum(1 for c in Campaign.objects.filter(entity_id=entity_id, status="sent",
                                                             sent_at__gte=timezone.now() - dt.timedelta(days=60))
                         if refresh_stats(c))}
