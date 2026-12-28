"""Thin API of module 8."""
from __future__ import annotations

import datetime as dt

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from omni import ai_tools
from omni.core.permissions import accessible_entities, ensure_perm

from . import memory
from . import permissions as perms
from . import services as svc
from .drivers import codes
from .models import AiModel, AiProvider, Conversation, Memory, Message, ToolCall, UsageProfile


def _entity(request, raw) -> int:
    try:
        entity_id = int(raw)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"entity": ["Required."]}) from None
    if not accessible_entities(request.user).filter(pk=entity_id).exists():
        raise NotFound()
    return entity_id


def _refusal(e: svc.AiError) -> Response:
    return Response({"message": str(e), "code": "ai_refused"}, status=409)


def _message(m: Message) -> dict:
    return {"id": m.pk, "role": m.role, "content": m.content, "model": str(m.model) if m.model else None,
            "tool": m.data.get("tool"), "skills_loaded": m.data.get("skills_loaded") or [],
            "created_at": m.created_at}


def _conversation(c: Conversation, full: bool = False) -> dict:
    out = {"id": c.pk, "title": c.title, "profile": c.profile_code, "updated_at": c.updated_at,
           "category": c.category, "summary": c.summary, "origin": c.origin.get("label", "") if c.origin else ""}
    if full:
        out["messages"] = [_message(m) for m in c.messages.all()
                           if m.role != "tool" and (m.content or m.role == "user")]
        out["pending"] = [{"id": t.pk, "tool": t.tool, "access": t.access, "arguments": t.arguments}
                          for t in c.tool_calls.filter(status=ToolCall.Status.PENDING)]
    return out


@api_view(["GET", "POST"])
def conversations(request):
    """A01 / list of my conversations."""
    entity_id = _entity(request, request.query_params.get("entity") or request.data.get("entity"))
    if request.method == "POST":
        try:
            c = svc.start_conversation(user=request.user, entity_id=entity_id,
                                       profile_code=str(request.data.get("profile", "chat")))
        except svc.AiError as e:
            return _refusal(e)
        return Response(_conversation(c, True), status=201)
    ensure_perm(request.user, perms.USE, entity_id=entity_id)
    qs = Conversation.objects.filter(user=request.user, entity_id=entity_id)
    if q := str(request.query_params.get("q", "")).strip():                    # v0.2: history search
        qs = qs.filter(Q(title__icontains=q) | Q(summary__icontains=q) | Q(category__icontains=q)
                       | Q(messages__content__icontains=q)).distinct()
    if cat := request.query_params.get("category"):
        qs = qs.filter(category=cat)
    return Response([_conversation(c) for c in qs[:100]])


@api_view(["GET", "PATCH", "DELETE"])
def conversation_detail(request, pk: int):
    c = get_object_or_404(Conversation, pk=pk, user=request.user)
    if request.method == "DELETE":
        c.delete()
        return Response(status=204)
    if request.method == "PATCH":                                                  # v0.2: rename
        title = str(request.data.get("title", "")).strip()[:200]
        if not title:
            raise serializers.ValidationError({"title": ["Required."]})
        Conversation.objects.filter(pk=c.pk).update(title=title)
        c.refresh_from_db()
    return Response(_conversation(c, True))


@api_view(["POST"])
def close(request, pk: int):
    """v0.2 RG14 — leave a conversation: it is summed up and filed in memory."""
    c = get_object_or_404(Conversation, pk=pk, user=request.user)
    return Response(_conversation(svc.close_conversation(user=request.user, conversation=c)))


def _memory(m: Memory) -> dict:
    return {"id": m.pk, "kind": m.kind, "category": m.category, "title": m.title, "keywords": m.keywords,
            "content": m.content, "conversation_id": m.conversation_id, "uses": m.uses,
            "updated_at": m.updated_at, "expires_at": m.expires_at}


@api_view(["GET", "POST"])
def memories(request):
    """v0.2 — « My memory »: only the person's own memories, never anyone else's (RG10)."""
    entity_id = _entity(request, request.query_params.get("entity") or request.data.get("entity"))
    ensure_perm(request.user, perms.USE, entity_id=entity_id)
    if request.method == "POST":
        d = request.data
        m = memory.remember(user=request.user, entity_id=entity_id, category=str(d.get("category", "")),
                            title=str(d.get("title", "")), content=str(d.get("content", "")),
                            keywords=str(d.get("keywords", "")), kind=str(d.get("kind", "fact")))
        return Response(_memory(m), status=201)
    qs = memory._live(request.user, entity_id)
    if cat := request.query_params.get("category"):
        qs = qs.filter(category=cat)
    if q := str(request.query_params.get("q", "")).strip():
        qs = qs.filter(Q(title__icontains=q) | Q(keywords__icontains=q) | Q(content__icontains=q))
    return Response({"categories": [{"category": c, "count": n} for c, n in memory.categories(request.user,
                                                                                               entity_id)],
                     "data": [_memory(m) for m in qs[:300]]})


@api_view(["PATCH", "DELETE"])
def memory_detail(request, pk: int):
    m = get_object_or_404(Memory, pk=pk, user=request.user)
    if request.method == "DELETE":
        m.delete()
        return Response(status=204)
    fields = {k: str(v) for k, v in request.data.items() if k in ("category", "title", "content", "keywords",
                                                                  "kind")}
    if "content" in fields:
        fields["text"] = fields.pop("content")
    return Response(_memory(memory.update(m, **fields)))


@api_view(["POST"])
def send(request, pk: int):
    """A02, A03."""
    c = get_object_or_404(Conversation, pk=pk, user=request.user)
    try:
        skills = request.data.get("skills")
        skills = [str(s) for s in skills] if isinstance(skills, list) else None
        svc.send_message(user=request.user, conversation=c, text=str(request.data.get("text", "")), skills=skills)
    except svc.AiError as e:
        return _refusal(e)
    return Response(_conversation(c, True))


@api_view(["GET"])
def mention_suggestions(request):
    """Suggestions while typing « @ » (installed apps) or « __ » (people), own organisation first."""
    from . import mentions
    entity_id = _entity(request, request.query_params.get("entity"))
    ensure_perm(request.user, perms.USE, entity_id=entity_id)
    return Response(mentions.suggestions(request.user, entity_id, str(request.query_params.get("q", ""))[:60],
                                         str(request.query_params.get("kind", ""))))


@api_view(["POST"])
def decide(request, pk: int):
    """A05 / A06 — confirm or refuse a pending action."""
    call = get_object_or_404(ToolCall, pk=pk, conversation__user=request.user)
    try:
        svc.decide_tool(user=request.user, call=call, confirm=bool(request.data.get("confirm")),
                        reason=str(request.data.get("reason", "")))
    except svc.AiError as e:
        return _refusal(e)
    return Response(_conversation(call.conversation, True))


@api_view(["POST"])
def run(request):
    """A07 — summarise, draft or extract a text."""
    entity_id = _entity(request, request.data.get("entity"))
    try:
        text = svc.run_profile(user=request.user, entity_id=entity_id, profile_code=str(request.data.get("profile")),
                               text=str(request.data.get("text", ""))[:50000])
    except svc.AiError as e:
        return _refusal(e)
    return Response({"text": text})


# ---- administration -----------------------------------------------------------------------------

def _provider(p: AiProvider) -> dict:
    return {"id": p.pk, "name": p.name, "driver": p.driver, "base_url": p.base_url, "is_local": p.is_local,
            "is_active": p.is_active, "has_key": bool(p.secret_encrypted), "options": p.options,
            "last_check_ok": p.last_check_ok, "last_check_at": p.last_check_at, "last_error": p.last_error,
            "models": [{"id": m.pk, "model_id": m.model_id, "label": m.label, "supports_tools": m.supports_tools,
                        "input_price": str(m.input_price), "output_price": str(m.output_price),
                        "currency": m.currency, "is_active": m.is_active} for m in p.models.all()]}


@api_view(["GET", "POST"])
def providers(request):
    entity_id = _entity(request, request.query_params.get("entity") or request.data.get("entity"))
    ensure_perm(request.user, perms.ADMIN, entity_id=entity_id)
    if request.method == "POST":
        d = request.data
        p = svc.save_provider(actor=request.user, entity_id=entity_id, name=str(d.get("name", "")),
                              driver=str(d.get("driver", "")), base_url=str(d.get("base_url", "")),
                              api_key=d.get("api_key"), is_local=bool(d.get("is_local")),
                              options=d.get("options") or {})
        return Response(_provider(p), status=201)
    profiles = UsageProfile.objects.filter(entity_id=entity_id)
    return Response({
        "drivers": [{"code": c, "label": str(dict(AiProvider.Driver.choices).get(c, c))} for c in codes()],
        "providers": [_provider(p) for p in AiProvider.objects.filter(entity_id=entity_id).prefetch_related("models")],
        "profiles": [{"code": p.code, "label": p.label(), "model_id": p.model_id, "fallback_id": p.fallback_model_id,
                      "temperature": str(p.temperature), "max_tokens": p.max_tokens, "tools_enabled": p.tools_enabled}
                     for p in profiles],
        "tools": [{"name": t.name, "module": t.module, "access": t.access, "description": t.description}
                  for t in ai_tools.all_tools()]})


@api_view(["POST"])
def provider_test(request, pk: int):
    p = get_object_or_404(AiProvider, pk=pk, entity__in=accessible_entities(request.user))
    found = svc.test_provider(actor=request.user, provider=p)
    return Response({**_provider(p), "discovered": found[:200]})


@api_view(["POST"])
def provider_models(request, pk: int):
    p = get_object_or_404(AiProvider, pk=pk, entity__in=accessible_entities(request.user))
    d = request.data
    svc.save_model(actor=request.user, provider=p, model_id=str(d.get("model_id", "")),
                   label=str(d.get("label", "")), supports_tools=bool(d.get("supports_tools")),
                   input_price=d.get("input_price") or 0, output_price=d.get("output_price") or 0,
                   currency=str(d.get("currency") or "USD").upper()[:3],
                   is_active=d.get("is_active", True) is not False)
    return Response(_provider(p))


@api_view(["PUT"])
def profile(request, code: str):
    entity_id = _entity(request, request.data.get("entity"))
    d = request.data
    svc.save_profile(actor=request.user, entity_id=entity_id, code=code,
                     model_id=d.get("model_id") or None, fallback_id=d.get("fallback_id") or None,
                     tools_enabled=bool(d.get("tools_enabled", True)))
    return Response({"code": code})


@api_view(["GET"])
def usage(request):
    entity_id = _entity(request, request.query_params.get("entity"))
    since = timezone.localdate() - dt.timedelta(days=int(request.query_params.get("days", 30)))
    return Response(svc.usage_report(user=request.user, entity_id=entity_id, since=since))


__all__ = ["AiModel"]


# ── Skills: system, personal (written or imported), shared with the organization ─────────────
def _skill(s, user) -> dict:
    from . import skills
    if isinstance(s, skills.SystemSkill):
        return {"id": None, "kind": "system", "name": s.name, "description": s.description, "content": s.content,
                "owner": None, "is_owner": False, "can_edit": False, "is_active": True, "editors": []}
    mine = s.owner_id == user.pk
    return {"id": s.pk, "kind": "shared" if s.scope == "shared" else "personal", "scope": s.scope,
            "name": s.name, "description": s.description, "content": s.content, "is_active": s.is_active,
            "imported_from": s.imported_from,
            "owner": {"id": s.owner_id, "name": s.owner.get_full_name() or s.owner.get_username()},
            "is_owner": mine, "can_edit": skills.can_edit(user, s),
            "editors": ([{"id": e.user_id, "name": e.user.get_full_name() or e.user.get_username()}
                         for e in s.editors.select_related("user")] if mine else []),
            "updated_at": s.updated_at,
            "updated_by": (s.updated_by.get_full_name() or s.updated_by.get_username()) if s.updated_by else None}


@api_view(["GET", "POST"])
def skills_view(request):
    """GET: the three lists; POST: write one (JSON) or import a .md file (multipart `file`)."""
    from . import skills
    entity_id = _entity(request, request.query_params.get("entity") or request.data.get("entity"))
    ensure_perm(request.user, perms.USE, entity_id=entity_id)
    if request.method == "POST":
        d = request.data
        scope = str(d.get("scope") or "personal")
        if f := request.FILES.get("file"):
            s = skills.import_file(user=request.user, entity_id=entity_id, filename=f.name, data=f.read(),
                                   scope=scope)
        else:
            s = skills.create(user=request.user, entity_id=entity_id, name=str(d.get("name", "")),
                              description=str(d.get("description", "")), content=str(d.get("content", "")),
                              scope=scope)
        return Response(_skill(s, request.user), status=201)
    mine = skills.visible(request.user, entity_id)
    return Response({
        "system": [_skill(s, request.user) for s in skills.SYSTEM],
        "personal": [_skill(s, request.user) for s in mine.filter(owner=request.user, scope="personal")],
        "shared": [_skill(s, request.user) for s in mine.filter(scope="shared")],
        "sharing": bool(skills.setting("skills.sharing", entity_id)),
        "enabled": bool(skills.setting("skills.enabled", entity_id)),
    })


@api_view(["GET", "PATCH", "DELETE"])
def skill_detail(request, pk: int):
    from . import skills
    from .models import Skill
    s = (Skill.objects.filter(pk=pk, entity__in=accessible_entities(request.user))
         .filter(Q(owner=request.user) | Q(scope=Skill.Scope.SHARED)).select_related("owner", "updated_by").first())
    if s is None:
        raise NotFound()
    if request.method == "DELETE":
        skills.delete(s, user=request.user)
        return Response(status=204)
    if request.method == "PATCH":
        fields = {k: v for k, v in request.data.items()
                  if k in ("name", "description", "content", "scope", "is_active")}
        s = skills.update(s, user=request.user, **fields)
    return Response(_skill(s, request.user))


@api_view(["PUT"])
def skill_editors(request, pk: int):
    """The owner of a shared skill chooses who else may change it: {"user_ids": [...]}."""
    from . import skills
    from .models import Skill
    s = get_object_or_404(Skill, pk=pk, owner=request.user)
    skills.set_editors(s, user=request.user, user_ids=list(request.data.get("user_ids") or []))
    return Response(_skill(s, request.user))
