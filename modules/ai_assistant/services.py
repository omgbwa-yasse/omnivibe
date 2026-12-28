"""Services of module 8 (docs/02-fonctionnalites.md). One function per activity.

Rules: RG01 rights of the user only · RG02 writes need confirmation · RG03 no external provider
without P01 · RG04 personal data masked for external providers (P02) · RG05 quotas P04/P05 ·
RG06 fallback model on error · RG07 tool results are data · RG08 at most P06 tool steps.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni import ai_tools
from omni.core import audit
from omni.core.permissions import PermissionDenied, ensure_perm, has_perm
from omni.core.secrets import decrypt_json, encrypt_json

from . import mentions
from . import permissions as perms
from .drivers import ChatResult, DriverError, get_driver
from .models import AiModel, AiProvider, Conversation, Message, ToolCall, UsageProfile, UsageRecord
from .settings import setting

SYSTEM_TEMPLATE = "ai_system_prompt"
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d .-]{7,}\d)(?!\d)")


class AiError(Exception):
    """Business refusal shown to the user (quota, policy, no model)."""


# ---- administration (A10–A13) ------------------------------------------------------------------

@transaction.atomic
def save_provider(*, actor, entity_id: int, name: str, driver: str, base_url: str, api_key: str | None = None,
                  is_local: bool = False, options: dict | None = None, provider: AiProvider | None = None
                  ) -> AiProvider:
    ensure_perm(actor, perms.ADMIN, entity_id=entity_id)
    if driver not in AiProvider.Driver.values:
        raise ValidationError({"driver": [_("Unknown driver.")]})
    if not name.strip():
        raise ValidationError({"name": [_("This field is required.")]})
    p = provider or AiProvider(entity_id=entity_id)
    p.name, p.driver, p.base_url, p.is_local, p.options = name.strip(), driver, base_url, is_local, options or {}
    if api_key is not None:
        p.secret_encrypted = encrypt_json({"key": api_key}) if api_key else ""
    p.last_check_ok = False if provider is None else p.last_check_ok
    p.save()
    audit.log(actor=actor, action="ai.provider_saved", obj=p, data={"driver": driver, "local": is_local})
    return p


def driver_for(provider: AiProvider):
    key = decrypt_json(provider.secret_encrypted).get("key", "") if provider.secret_encrypted else ""
    return get_driver(provider.driver)(base_url=provider.base_url, api_key=key, options=provider.options)


def test_provider(*, actor, provider: AiProvider) -> list[str]:
    """A11 — connection test; returns the models the provider lists (if its protocol allows)."""
    ensure_perm(actor, perms.ADMIN, entity_id=provider.entity_id)
    provider.last_check_at = timezone.now()
    try:
        found = driver_for(provider).list_models()
        provider.last_check_ok, provider.last_error = True, ""
    except DriverError as e:
        found, provider.last_check_ok, provider.last_error = [], False, str(e)[:500]
    provider.save(update_fields=["last_check_at", "last_check_ok", "last_error"])
    return found


@transaction.atomic
def save_model(*, actor, provider: AiProvider, model_id: str, **fields) -> AiModel:
    ensure_perm(actor, perms.ADMIN, entity_id=provider.entity_id)
    if not model_id.strip():
        raise ValidationError({"model_id": [_("This field is required.")]})
    m, _created = AiModel.objects.update_or_create(provider=provider, model_id=model_id.strip(), defaults=fields)
    audit.log(actor=actor, action="ai.model_saved", obj=provider, data={"model": m.model_id})
    return m


@transaction.atomic
def save_profile(*, actor, entity_id: int, code: str, model_id: int | None, fallback_id: int | None = None,
                 **fields) -> UsageProfile:
    ensure_perm(actor, perms.ADMIN, entity_id=entity_id)
    profile = UsageProfile.objects.get(entity_id=entity_id, code=code)
    for mid in (model_id, fallback_id):
        if mid and not AiModel.objects.filter(pk=mid, provider__entity_id=entity_id).exists():
            raise ValidationError({"model": [_("Choose a model of this entity.")]})
    profile.model_id, profile.fallback_model_id = model_id, fallback_id
    for k, v in fields.items():
        setattr(profile, k, v)
    profile.save()
    audit.log(actor=actor, action="ai.profile_saved", obj=profile, data={"model": model_id, "fallback": fallback_id})
    return profile


# ---- policy, masking, quotas (RG03–RG05) ---------------------------------------------------------

def allowed_model(model: AiModel | None, entity_id: int) -> bool:
    if model is None or not model.is_active or not model.provider.is_active:
        return False
    return model.provider.is_local or bool(setting("policy.allow_external", entity_id))


def mask(text: str) -> str:
    return PHONE.sub("[téléphone]", EMAIL.sub("[courriel]", text))


def _month_start() -> dt.datetime:
    now = timezone.now()
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def check_quotas(*, user, entity_id: int) -> None:
    tokens = int(setting("quota.user_monthly_tokens", entity_id, user) or 0)
    if tokens:
        used = UsageRecord.objects.filter(entity_id=entity_id, user=user, created_at__gte=_month_start()).aggregate(
            n=Sum("input_tokens") + Sum("output_tokens"))["n"] or 0
        if used >= tokens:
            raise AiError(_("Your monthly AI quota is used up."))
    cap = Decimal(str(setting("quota.entity_monthly_cost", entity_id) or 0))
    if cap:
        spent = UsageRecord.objects.filter(entity_id=entity_id, created_at__gte=_month_start()).aggregate(
            s=Sum("cost"))["s"] or Decimal("0")
        if spent >= cap:
            raise AiError(_("The monthly AI budget of the entity is used up."))


# ---- model call with routing and fallback (A03, RG06) -------------------------------------------

def call_model(*, user, entity_id: int, profile: UsageProfile, messages: list[dict], tools: list[dict] | None
               ) -> tuple[ChatResult, AiModel]:
    candidates: list[AiModel] = [m for m in (profile.model, profile.fallback_model)
                                 if m is not None and allowed_model(m, entity_id)]
    if not candidates:
        raise AiError(_("No allowed AI model: an administrator must configure one (external providers need P01)."))
    check_quotas(user=user, entity_id=entity_id)
    last_error = ""
    for model in candidates:
        external = not model.provider.is_local
        payload = [{**m, "content": mask(m["content"])} if external and setting("policy.mask_personal_data",
                                                                                  entity_id) and m.get("content")
                   else m for m in messages]
        started = time.monotonic()
        try:
            result = driver_for(model.provider).chat(
                model=model.model_id, messages=payload, tools=tools if model.supports_tools else None,
                temperature=float(profile.temperature), max_tokens=profile.max_tokens)
        except DriverError as e:
            last_error = str(e)[:300]
            UsageRecord.objects.create(entity_id=entity_id, user=user, model=model, profile_code=profile.code,
                                       ok=False, error=last_error, currency=model.currency,
                                       latency_ms=int((time.monotonic() - started) * 1000))
            continue
        UsageRecord.objects.create(entity_id=entity_id, user=user, model=model, profile_code=profile.code,
                                   input_tokens=result.input_tokens, output_tokens=result.output_tokens,
                                   cost=model.cost(result.input_tokens, result.output_tokens),
                                   currency=model.currency, latency_ms=int((time.monotonic() - started) * 1000))
        _emit_usage(entity_id, result)
        return result, model
    raise AiError(_("The AI service did not answer: %(error)s") % {"error": last_error})


def _emit_usage(entity_id: int, result: ChatResult) -> None:
    """ai.usage_recorded (after commit) — metered by Omni Cloud billing (124) when installed."""
    from omni.events import bus
    payload = {"entity_id": entity_id, "input_tokens": result.input_tokens, "output_tokens": result.output_tokens}
    transaction.on_commit(lambda: bus.publish("ai.usage_recorded", payload))


# ---- conversation and agent loop (A01–A08) ------------------------------------------------------

def _profile(entity_id: int, code: str) -> UsageProfile:
    profile = UsageProfile.objects.select_related("model__provider", "fallback_model__provider").filter(
        entity_id=entity_id, code=code, is_active=True).first()
    if profile is None:
        raise AiError(_("Unknown AI profile."))
    return profile


def _system(entity_id: int) -> str:
    from modules.documents.services import render_text
    return render_text(entity_id=entity_id, code=SYSTEM_TEMPLATE, context={})[1]


def _tool_specs(entity_id: int = 0) -> list[dict]:
    return [{"name": t.name, "description": t.description, "parameters": t.parameters}
            for t in ai_tools.exposed(entity_id)]


def _mentioned(conv: Conversation) -> tuple[list[dict], list[dict]]:
    """Apps and people mentioned in the user's latest message (they scope the next answer)."""
    last = conv.messages.filter(role=Message.Role.USER).order_by("-id").values_list("content", flat=True).first()
    return mentions.found(conv.user, conv.entity_id, last or "")


def _history(conv: Conversation) -> list[dict]:
    from . import memory
    system = _system(conv.entity_id)
    if extra := ai_tools.system_addendum(conv.entity_id):
        system = f"{system}\n\n{extra}" if system else extra
    if index := memory.index_line(conv.user, conv.entity_id):                    # RG11: categories only
        system = f"{system}\n\n{index}"
    from . import skills
    if listing := skills.index_line(conv.user, conv.entity_id):                  # names and one-liners only
        system = f"{system}\n\n{listing}" if system else listing
    if line := mentions.system_line(*_mentioned(conv), mentions.signs(conv.entity_id)[1]):   # P13, P14
        system = f"{system}\n\n{line}" if system else line
    last = conv.messages.filter(role=Message.Role.USER).order_by("-id").values_list("content", flat=True).first()
    if line := mentions.extra_lines(conv.user, conv.entity_id, last or ""):            # tagged agents
        system = f"{system}\n\n{line}" if system else line
    asked = conv.messages.filter(role=Message.Role.USER).order_by("-id").values_list("data", flat=True).first()
    if asked and asked.get("skills"):                                                  # skills a screen asked for
        text, _loaded = skills.injected(conv.user, conv.entity_id, asked["skills"])
        if text:
            system = f"{system}\n\n{text}" if system else text
    out: list[dict] = [{"role": "system", "content": system}]
    for m in conv.messages.all():
        item: dict = {"role": m.role, "content": m.content}
        if m.role == "assistant" and m.data.get("tool_calls"):
            item["tool_calls"] = m.data["tool_calls"]
        if m.role == "tool":
            item["tool_call_id"], item["name"] = m.data.get("call_id", ""), m.data.get("tool", "")
        out.append(item)
    return ai_tools.shape_history(conv.entity_id, out)


def start_conversation(*, user, entity_id: int, profile_code: str = "chat") -> Conversation:
    """A01."""
    ensure_perm(user, perms.USE, entity_id=entity_id)
    _profile(entity_id, profile_code)
    return Conversation.objects.create(entity_id=entity_id, user=user, profile_code=profile_code)


def _run_tool(conv: Conversation, call: ToolCall, user) -> None:
    tool = ai_tools.get(call.tool)
    try:
        if tool is None:
            raise ValueError("unknown tool")
        result = tool.handler(user=user, entity_id=conv.entity_id, **call.arguments)
        call.status, call.result = ToolCall.Status.DONE, result
    except (PermissionDenied, ValidationError, TypeError, ValueError) as e:     # RG01: refused by the module
        call.status, call.result = ToolCall.Status.FAILED, {"error": str(e)[:300]}
    call.save()
    Message.objects.create(conversation=conv, role=Message.Role.TOOL, data={"call_id": call.call_id, "tool": call.tool},
                           content=json.dumps(call.result, ensure_ascii=False, default=str)[:20000])
    audit.log(actor=user, action="ai.tool_called", obj=conv,
              data={"tool": call.tool, "status": call.status, "arguments": call.arguments})


def _continue(conv: Conversation, user) -> Message:
    """Ask the model until it answers in text, runs read tools, stops on a write tool (RG02, RG08)."""
    profile = _profile(conv.entity_id, conv.profile_code)
    tools = _tool_specs(conv.entity_id) if profile.tools_enabled else None
    apps, _people = _mentioned(conv)
    tools = mentions.narrow(tools, apps, {t.name: t.module for t in ai_tools.all_tools()})
    for _step in range(int(setting("agent.max_steps", conv.entity_id))):
        result, model = call_model(user=user, entity_id=conv.entity_id, profile=profile,
                                   messages=_history(conv), tools=tools)
        answer = Message.objects.create(conversation=conv, role=Message.Role.ASSISTANT, content=result.text,
                                        model=model, data={"tool_calls": result.tool_calls} if result.tool_calls
                                        else {})
        if not result.tool_calls:
            return answer
        pending = False
        for c in result.tool_calls:
            tool = ai_tools.get(c["name"])
            access = tool.access if tool else "read"
            call = ToolCall.objects.create(conversation=conv, call_id=c["id"] or c["name"], tool=c["name"],
                                           access=access, arguments=c.get("arguments") or {},
                                           status=ToolCall.Status.PENDING)
            if access == "read":
                _run_tool(conv, call, user)
            else:
                pending = True
        if pending:
            return answer                                     # the user decides (confirm_tool / refuse_tool)
    return Message.objects.create(conversation=conv, role=Message.Role.ASSISTANT,
                                  content=_("I stopped after too many steps. Rephrase or split the question."))


def _answered(conv: Conversation) -> None:
    """Module 140 replies in the thread where the AI was tagged (conversation.origin)."""
    if conv.origin:
        ai_tools.answered(conv)


def close_conversation(*, user, conversation: Conversation) -> Conversation:
    """v0.2 (RG14): the user leaves the conversation: it is summed up and filed in memory."""
    if conversation.user_id != user.pk:
        raise PermissionDenied(perms.USE)
    from . import memory
    if conversation.summarized_at is None or conversation.summarized_at < conversation.updated_at:
        memory.summarize(conversation)
        conversation.refresh_from_db()
    return conversation


def send_message(*, user, conversation: Conversation, text: str, skills: list[str] | None = None) -> Message:
    """A02, A03 — the user's question and the assistant's answer."""
    if conversation.user_id != user.pk:
        raise PermissionDenied(perms.USE)
    ensure_perm(user, perms.USE, entity_id=conversation.entity_id)
    if not text.strip():
        raise ValidationError({"text": [_("Write a message.")]})
    if conversation.tool_calls.filter(status=ToolCall.Status.PENDING).exists():
        raise ValidationError({"text": [_("Confirm or refuse the pending action first.")]})
    data = {}
    if skills:
        from . import skills as skill_lib
        data = {"skills": [str(s)[:80] for s in skills[:8]]}
        data["skills_loaded"] = skill_lib.injected(user, conversation.entity_id, data["skills"])[1]
    Message.objects.create(conversation=conversation, role=Message.Role.USER, content=text.strip()[:20000], data=data)
    if not conversation.title:
        conversation.title = text.strip()[:80]
    conversation.save()
    answer = _continue(conversation, user)
    _answered(conversation)
    return answer


def decide_tool(*, user, call: ToolCall, confirm: bool, reason: str = "") -> Message:
    """A05 confirm / A06 refuse a write or sensitive tool call (RG02)."""
    conv = call.conversation
    if conv.user_id != user.pk:
        raise PermissionDenied(perms.USE)
    if call.status != ToolCall.Status.PENDING:
        raise ValidationError({"call": [_("This action has already been decided.")]})
    if confirm and call.access == "sensitive" and not reason.strip():
        raise ValidationError({"reason": [_("A reason is required for a sensitive action.")]})
    call.decided_by, call.decided_at = user, timezone.now()
    if confirm:
        _run_tool(conv, call, user)
    else:
        call.status, call.result = ToolCall.Status.REFUSED, {"refused": True}
        call.save()
        Message.objects.create(conversation=conv, role=Message.Role.TOOL,
                               data={"call_id": call.call_id, "tool": call.tool},
                               content=json.dumps({"error": "The user refused this action."}))
        audit.log(actor=user, action="ai.tool_refused", obj=conv, data={"tool": call.tool})
    if conv.tool_calls.filter(status=ToolCall.Status.PENDING).exists():
        return conv.messages.last()  # type: ignore[return-value]
    answer = _continue(conv, user)
    _answered(conv)
    return answer


def run_profile(*, user, entity_id: int, profile_code: str, text: str) -> str:
    """A07 — one-shot use (summarise, draft, extract) without tools or history."""
    ensure_perm(user, perms.USE, entity_id=entity_id)
    result, _model = call_model(user=user, entity_id=entity_id, profile=_profile(entity_id, profile_code),
                                messages=[{"role": "system", "content": _system(entity_id)},
                                          {"role": "user", "content": text}], tools=None)
    return result.text


def usage_report(*, user, entity_id: int, since: dt.date) -> dict:
    """R01 — usage and cost per model and per user since a date."""
    ensure_perm(user, perms.VIEW_USAGE, entity_id=entity_id)
    qs = UsageRecord.objects.filter(entity_id=entity_id, created_at__date__gte=since)
    by_model = qs.values("model__label", "model__model_id", "currency").annotate(
        calls=Count("id"), input=Sum("input_tokens"), output=Sum("output_tokens"), cost=Sum("cost"))
    by_user = qs.values("user__username").annotate(input=Sum("input_tokens"), output=Sum("output_tokens"),
                                                   cost=Sum("cost"))
    return {"since": since.isoformat(), "calls": qs.count(), "errors": qs.filter(ok=False).count(),
            "by_model": [{**r, "cost": str(r["cost"])} for r in by_model],
            "by_user": [{**r, "cost": str(r["cost"])} for r in by_user]}


def purge_conversations(now: dt.datetime | None = None) -> int:
    """A09 — conversations idle for more than P03 days."""
    now = now or timezone.now()
    total = 0
    for entity_id in Conversation.objects.values_list("entity_id", flat=True).distinct():
        limit = now - dt.timedelta(days=int(setting("retention_days", entity_id)))
        total += Conversation.objects.filter(entity_id=entity_id, updated_at__lt=limit).delete()[1].get(
            "omni_ai_assistant.Conversation", 0)
    return total


def can_admin(user, entity_id: int) -> bool:
    return has_perm(user, perms.ADMIN, entity_id=entity_id)
