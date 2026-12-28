"""Rules of module 143 Formulaires (docs/02-fonctionnalites.md).

RG01 — a form is published only with at least one input field, unique technical names and valid choices.
RG02 — a public answer is accepted only while the form is published, before `close_at` and under `max_submissions`.
RG03 — anti-spam: a filled honeypot (`_hp`) marks the answer as spam; more than P02 answers per hour from one
       address are refused; an allowed-websites list, when set, is enforced.
RG04 — each field is checked by its type (email, phone, numbers with min/max, dates, choices, pattern, length);
       a field hidden by its condition (`visible_if`) is neither required nor kept.
RG05 — consent is required when the form asks for it; one answer per email when `one_per_email`.
RG06 — answers are numbered (P01), counted on the form and announced by `forms.submission.received`
       (add-ons create the lead, the contact, the workflow…).
RG07 — answers older than the retention period (form, else P03) are anonymized by the nightly task.
RG08 — the IP address is never stored in clear: only a salted hash, used for the rate limit.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from django.utils.html import escape
from django.utils.translation import gettext as _

from omni.core.settings import get_setting
from omni.vertical import BusinessRuleError, assign_number, declare, emit, payload, require

from .models import Form, FormField, Submission

M = "forms"
declare(M, ["forms.submission.received", "forms.submission.done"])

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE = re.compile(r"^\+?[0-9 ().-]{6,20}$")
URL = re.compile(r"^https?://[^\s]+$", re.I)


def _p(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


# ── Building ──────────────────────────────────────────────────────────────────────────────────


def check_field(f: FormField) -> None:
    """RG01 field level: choices for the choice types, coherent bounds, valid pattern."""
    if f.kind in FormField.CHOICES:
        require(
            isinstance(f.options, list) and len([o for o in f.options if str(o).strip()]) >= 1,
            "RG01",
            _("Give at least one choice."),
            "options",
        )
    if f.min_value is not None and f.max_value is not None:
        require(f.min_value <= f.max_value, "RG01", _("The minimum is above the maximum."), "min_value")
    if f.pattern:
        try:
            re.compile(f.pattern)
        except re.error:
            raise BusinessRuleError("RG01", _("Invalid pattern."), "pattern") from None
    if f.visible_if:
        require(
            isinstance(f.visible_if, dict) and f.visible_if.get("field"),
            "RG01",
            _("The condition needs a field."),
            "visible_if",
        )
    if not f.key:
        f.key = re.sub(r"[^a-z0-9_]+", "_", (f.label or "champ").lower()).strip("_")[:60] or f"champ_{f.order}"


def guard_publish(form: Form, actor, data) -> None:
    inputs = [f for f in form.fields.all() if f.kind not in FormField.DISPLAY]
    require(bool(inputs), "RG01", _("Add at least one field before publishing."))
    keys = [f.key for f in inputs]
    require(len(keys) == len(set(keys)), "RG01", _("Two fields share the same technical name."))
    for f in inputs:
        check_field(f)


def effect_publish(form: Form, actor, data) -> None:
    form.published_at = form.published_at or timezone.now()


def duplicate(form: Form, actor, data) -> dict:
    """S03 — copy the form and its fields as a new draft (answers are not copied)."""
    fields = list(form.fields.all())
    base = f"{form.code}-copie"
    code, i = base, 1
    while Form.objects.filter(entity_id=form.entity_id, code=code).exists():
        i += 1
        code = f"{base}{i}"
    copy = Form.objects.get(pk=form.pk)
    copy.pk = None
    copy.id = None
    copy.code, copy.name, copy.status, copy.submissions_count = code, f"{form.name} (copie)", "draft", 0
    copy.published_at = None
    from .models import _slug

    copy.slug = _slug()
    copy.created_by = actor
    copy.save()
    for f in fields:
        f.pk = None
        f.id = None
        f.form = copy
        f.save()
    return {"id": copy.pk, "code": copy.code}


# ── Answering ─────────────────────────────────────────────────────────────────────────────────


def _visible(f: FormField, values: dict) -> bool:
    cond = f.visible_if or {}
    if not cond.get("field"):
        return True
    v = values.get(cond["field"])
    seq = v if isinstance(v, list) else [v]
    if "equals" in cond:
        return str(cond["equals"]) in [str(x) for x in seq]
    if "in" in cond:
        return any(str(x) in [str(c) for c in cond["in"]] for x in seq)
    if "filled" in cond:
        return bool(v) == bool(cond["filled"])
    return True


def _clean(f: FormField, raw) -> object:
    """RG04 — one value by field type; raises BusinessRuleError with the field key."""

    def bad(msg: str):
        raise BusinessRuleError("RG04", msg, f.key)

    if f.kind == "checkboxes":
        vals = raw if isinstance(raw, list) else [v for v in str(raw or "").split(",") if v.strip()]
        vals = [str(v).strip() for v in vals]
        opts = [str(o) for o in f.options]
        if any(v not in opts for v in vals):
            bad(_("Choose among the proposed answers."))
        return vals
    if f.kind == "checkbox":
        return str(raw).lower() in ("1", "true", "on", "yes", "oui")
    text = "" if raw is None else str(raw).strip()
    if text == "":
        return ""
    if f.max_length and len(text) > f.max_length:
        bad(_("At most %(n)s characters.") % {"n": f.max_length})
    if len(text) > 10000:
        bad(_("Answer too long."))
    if f.kind == "email" and not EMAIL.match(text):
        bad(_("Enter a valid email address."))
    if f.kind == "phone" and not PHONE.match(text):
        bad(_("Enter a valid phone number."))
    if f.kind == "url" and not URL.match(text):
        bad(_("Enter an address starting with http:// or https://."))
    if f.kind in ("number", "decimal", "rating", "scale"):
        try:
            n = Decimal(text.replace(",", "."))
        except InvalidOperation:
            bad(_("Enter a number."))
        if f.kind in ("number", "rating", "scale") and n != n.to_integral_value():
            bad(_("Enter a whole number."))
        lo = {"rating": Decimal(1), "scale": Decimal(0)}.get(f.kind, f.min_value)
        hi = {"rating": Decimal(5), "scale": Decimal(10)}.get(f.kind, f.max_value)
        if lo is not None and n < lo:
            bad(_("At least %(n)s.") % {"n": lo})
        if hi is not None and n > hi:
            bad(_("At most %(n)s.") % {"n": hi})
        return str(n)
    if f.kind == "date":
        try:
            dt.date.fromisoformat(text)
        except ValueError:
            bad(_("Enter a date (YYYY-MM-DD)."))
    if f.kind == "time":
        try:
            dt.time.fromisoformat(text)
        except ValueError:
            bad(_("Enter a time (HH:MM)."))
    if f.kind == "datetime":
        try:
            dt.datetime.fromisoformat(text)
        except ValueError:
            bad(_("Enter a date and a time."))
    if f.kind in ("select", "radio") and text not in [str(o) for o in f.options]:
        bad(_("Choose among the proposed answers."))
    if f.kind == "country" and not re.fullmatch(r"[A-Za-z]{2}", text):
        bad(_("Enter a country code (2 letters)."))
    if f.pattern and not re.fullmatch(f.pattern, text):
        bad(_("The answer does not have the expected format."))
    return text


def validate_answers(form: Form, data: dict) -> dict:
    """RG04 — every field checked; the first errors are returned all together (field key → message)."""
    fields = [f for f in form.fields.all() if f.kind not in FormField.DISPLAY]
    raw = {f.key: data.get(f.key, f.default if f.kind == "hidden" else None) for f in fields}
    out, errors = {}, {}
    for f in fields:
        if not _visible(f, raw):
            continue
        try:
            v = _clean(f, raw[f.key])
        except BusinessRuleError as e:
            errors[f.key] = e.messages[0]
            continue
        if f.required and v in ("", [], False):
            errors[f.key] = f"[RG04] {_('This field is required.')}"
            continue
        out[f.key] = v
    if errors:
        from django.core.exceptions import ValidationError

        raise ValidationError(errors)
    return out


def ip_hash(ip: str | None) -> str:
    """RG08 — salted hash, never the address itself."""
    if not ip:
        return ""
    return hashlib.sha256(f"{settings.SECRET_KEY}:{ip}".encode()).hexdigest()


def is_open(form: Form) -> bool:
    if form.status != Form.Status.PUBLISHED or form.archived_at:
        return False
    if form.close_at and timezone.now() >= form.close_at:
        return False
    return not (form.max_submissions and form.submissions_count >= form.max_submissions)


@transaction.atomic
def submit(
    *,
    form: Form,
    data: dict,
    source: str = "web",
    ip: str | None = None,
    origin: str = "",
    page_url: str = "",
    actor=None,
) -> Submission:
    """F04 — A public (or typed-in) answer. Spam is stored as such (status spam) and announced to no one."""
    form = Form.objects.select_for_update().get(pk=form.pk)
    if source != "manual":
        require(is_open(form), "RG02", _("This form is not accepting answers."))
        host = re.sub(r"^https?://", "", origin or "").split("/")[0].split(":")[0].lower()
        if form.allowed_origins and host and host not in {str(o).lower() for o in form.allowed_origins}:
            raise BusinessRuleError("RG03", _("This website may not send answers to this form."))
        h = ip_hash(ip)
        limit = int(_p("antispam.max_per_hour", form.entity_id) or 0)
        if h and limit:
            recent = Submission.objects.filter(
                form=form, ip_hash=h, created_at__gte=timezone.now() - dt.timedelta(hours=1)
            ).count()
            require(recent < limit, "RG03", _("Too many answers sent; try again later."))
    else:
        h = ""
    spam = bool(str(data.get("_hp", "")).strip())
    clean = {} if spam else validate_answers(form, data)
    consent = str(data.get("_consent", data.get("consent", ""))).lower() in ("1", "true", "on", "yes", "oui")
    if form.ask_consent and not spam and source != "manual":
        require(consent, "RG05", _("Please accept the use of your data."), "_consent")
    email = next((str(v) for f in form.fields.all() if f.kind == "email" and (v := clean.get(f.key))), "")
    if form.one_per_email and email and not spam:
        require(
            not Submission.objects.filter(form=form, email__iexact=email).exclude(status="spam").exists(),
            "RG05",
            _("An answer has already been sent with this email."),
            "email",
        )
    sub = Submission(
        entity_id=form.entity_id,
        form=form,
        data=clean,
        email=email,
        source=source,
        page_url=page_url[:500],
        origin=origin[:200],
        ip_hash=h,
        consent=consent,
        created_by=actor,
        status=Submission.Status.SPAM if spam else Submission.Status.RECEIVED,
    )
    if not spam:
        assign_number(sub, module=M, setting="numbering.pattern", name="submission")
    sub.save()
    if not spam:
        Form.objects.filter(pk=form.pk).update(submissions_count=F("submissions_count") + 1)
        emit(
            "forms.submission.received",
            payload(sub, actor, form_id=form.pk, form_code=form.code, target=form.target, target_ref=form.target_ref),
        )
    return sub


def effect_done(sub: Submission, actor, data) -> None:
    emit("forms.submission.done", payload(sub, actor, form_id=sub.form_id))


def mapped(sub: Submission) -> dict:
    """Interface for the add-ons: answers keyed by their `maps_to` (name, email, phone, company…)."""
    out = {}
    for f in sub.form.fields.all():
        if f.maps_to and f.key in sub.data and sub.data[f.key] not in ("", None, []):
            out[f.maps_to] = sub.data[f.key]
    if "email" not in out and sub.email:
        out["email"] = sub.email
    return out


def link(sub: Submission, ref: str, contact=None) -> None:
    """Interface for the add-ons: remember the record created from the answer."""
    Submission.objects.filter(pk=sub.pk).update(linked_ref=ref[:120], **({"contact": contact} if contact else {}))


# ── Retention (RG07) ──────────────────────────────────────────────────────────────────────────


def anonymize_expired(*, entity_id: int, today: dt.datetime | None = None) -> int:
    now = today or timezone.now()
    default = int(_p("retention.default_days", entity_id) or 0)
    n = 0
    for form in Form.objects.filter(entity_id=entity_id):
        days = form.retention_days or default
        if not days:
            continue
        qs = Submission.objects.filter(
            form=form, anonymized_at__isnull=True, created_at__lt=now - dt.timedelta(days=days)
        )
        n += qs.update(data={}, email="", ip_hash="", page_url="", anonymized_at=now)
    return n


# ── Reports ───────────────────────────────────────────────────────────────────────────────────


def summary(form: Form, actor=None, data=None) -> dict:
    """R02 — answers per choice for the choice fields, average for ratings and scales."""
    subs = list(form.submissions.exclude(status="spam").values_list("data", flat=True))
    out = []
    for f in form.fields.exclude(kind__in=FormField.DISPLAY):
        if f.kind in FormField.CHOICES:
            counts = {str(o): 0 for o in f.options}
            for d in subs:
                v = d.get(f.key)
                for x in v if isinstance(v, list) else [v]:
                    if x is not None and str(x) in counts:
                        counts[str(x)] += 1
            out.append({"key": f.key, "label": f.label, "counts": counts})
        elif f.kind in ("rating", "scale", "number", "decimal"):
            nums = [Decimal(str(d[f.key])) for d in subs if d.get(f.key) not in (None, "")]
            avg = str((sum(nums) / len(nums)).quantize(Decimal("0.01"))) if nums else None
            out.append({"key": f.key, "label": f.label, "answers": len(nums), "average": avg})
        else:
            out.append(
                {"key": f.key, "label": f.label, "answers": sum(1 for d in subs if d.get(f.key) not in (None, "", []))}
            )
    return {"total": len(subs), "fields": out}


# ── Public rendering (also used by the website module) ────────────────────────────────────────


def public_schema(form: Form) -> dict:
    return {
        "slug": form.slug,
        "name": form.name,
        "description": form.description,
        "open": is_open(form),
        "submit_label": form.submit_label,
        "ask_consent": form.ask_consent,
        "consent_text": form.consent_text,
        "fields": [
            {
                "key": f.key,
                "label": f.label,
                "kind": f.kind,
                "required": f.required,
                "placeholder": f.placeholder,
                "help": f.help_text,
                "options": f.options,
                "page": f.page,
                "width": f.width,
                "visible_if": f.visible_if,
                "default": f.default,
            }
            for f in form.fields.all()
        ],
    }


def render_html(
    form: Form, *, action: str, errors: dict | None = None, values: dict | None = None, message: str = ""
) -> str:
    """The form as escaped HTML (no script needed); `visible_if` is applied server side on send."""
    errors, values = errors or {}, values or {}
    if message:
        return f'<div class="omni-form-done">{escape(message)}</div>'
    if not is_open(form):
        return f'<div class="omni-form-closed">{escape(_("This form is closed."))}</div>'
    rows = [
        f'<form class="omni-form" method="post" action="{escape(action)}">',
        '<input type="text" name="_hp" value="" tabindex="-1" autocomplete="off" '
        'style="position:absolute;left:-9999px" aria-hidden="true">',
    ]
    if form.description:
        rows.append(f"<p>{escape(form.description)}</p>")
    if err := errors.get("__all__"):
        rows.append(f'<p class="omni-err" role="alert">{escape(" ".join(err) if isinstance(err, list) else err)}</p>')
    for f in form.fields.all():
        if f.kind == "heading":
            rows.append(f"<h3>{escape(f.label)}</h3>")
            continue
        if f.kind == "paragraph":
            rows.append(f"<p>{escape(f.label)}</p>")
            continue
        val = values.get(f.key, f.default)
        req = " required" if f.required and not f.visible_if else ""
        star = " *" if f.required else ""
        name = escape(f.key)
        if f.kind == "hidden":
            rows.append(f'<input type="hidden" name="{name}" value="{escape(str(val or ""))}">')
            continue
        rows.append(
            f'<div class="omni-field omni-{escape(f.width)}"><label for="f_{name}">{escape(f.label)}{star}</label>'
        )
        if f.kind == "textarea":
            rows.append(
                f'<textarea id="f_{name}" name="{name}" rows="4" placeholder="{escape(f.placeholder)}"{req}>'
                f"{escape(str(val or ''))}</textarea>"
            )
        elif f.kind in ("select", "country"):
            opts = f.options if f.kind == "select" else []
            inner = "".join(
                f"<option{' selected' if str(o) == str(val) else ''}>{escape(str(o))}</option>" for o in opts
            )
            if f.kind == "country":
                rows.append(f'<input id="f_{name}" name="{name}" maxlength="2" value="{escape(str(val or ""))}"{req}>')
            else:
                rows.append(f'<select id="f_{name}" name="{name}"{req}><option value=""></option>{inner}</select>')
        elif f.kind in ("radio", "checkboxes"):
            t = "radio" if f.kind == "radio" else "checkbox"
            for o in f.options:
                rows.append(
                    f'<label class="omni-opt"><input type="{t}" name="{name}" value="{escape(str(o))}"> '
                    f"{escape(str(o))}</label>"
                )
        elif f.kind == "checkbox":
            rows.append(f'<input id="f_{name}" type="checkbox" name="{name}" value="1"{req}>')
        else:
            t = {
                "email": "email",
                "phone": "tel",
                "number": "number",
                "decimal": "number",
                "date": "date",
                "time": "time",
                "datetime": "datetime-local",
                "url": "url",
                "rating": "number",
                "scale": "number",
            }.get(f.kind, "text")
            extra = ' step="any"' if f.kind == "decimal" else ""
            if f.kind == "rating":
                extra = ' min="1" max="5"'
            elif f.kind == "scale":
                extra = ' min="0" max="10"'
            rows.append(
                f'<input id="f_{name}" type="{t}" name="{name}" value="{escape(str(val or ""))}" '
                f'placeholder="{escape(f.placeholder)}"{extra}{req}>'
            )
        if f.help_text:
            rows.append(f"<small>{escape(f.help_text)}</small>")
        if e := errors.get(f.key):
            rows.append(
                f'<span class="omni-err" role="alert">{escape(" ".join(e) if isinstance(e, list) else e)}</span>'
            )
        rows.append("</div>")
    if form.ask_consent:
        rows.append(
            f'<label class="omni-consent"><input type="checkbox" name="_consent" value="1" required> '
            f"{escape(form.consent_text)}</label>"
        )
        if e := errors.get("_consent"):
            rows.append(
                f'<span class="omni-err" role="alert">{escape(" ".join(e) if isinstance(e, list) else e)}</span>'
            )
    rows.append(f'<button type="submit">{escape(form.submit_label)}</button></form>')
    return "\n".join(rows)


FORM_CSS = """.omni-form{display:flex;flex-wrap:wrap;gap:12px;max-width:640px}
.omni-field{display:flex;flex-direction:column;
gap:4px;flex:1 1 100%}.omni-half{flex:1 1 calc(50% - 12px)}
.omni-form input,.omni-form select,.omni-form textarea{padding:8px;
border:1px solid #cbd5e1;border-radius:6px;font:inherit}.omni-form button{padding:10px 18px;border:0;border-radius:6px;
background:var(--primary,#2563eb);color:#fff;font-weight:600;cursor:pointer}.omni-err{color:#b91c1c;font-size:.9em}
.omni-form-done{padding:16px;border-radius:8px;background:#ecfdf5;color:#065f46}
.omni-consent{flex:1 1 100%;font-size:.9em}"""
