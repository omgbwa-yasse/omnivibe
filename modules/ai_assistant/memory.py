"""Memory of the assistant (docs/08-memoire.md, RG10–RG14).

Three levels, so the model reads little: (1) the categories with their counts are in every system prompt;
(2) `mem ls <category>` / `mem find "words"` give one-line titles; (3) `mem get <id>` gives one content.
Memory is personal: a person's memories are never shown to anyone else, administrators included."""

from __future__ import annotations

import datetime as dt
import re
import shlex

from django.core.exceptions import ValidationError
from django.db.models import Count, F, Q
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _

from .models import Conversation, Memory
from .settings import setting

KINDS = {k for k, _l in Memory.Kind.choices}
# Never remembered (RG13): secrets, bank and card numbers.
_SECRET = re.compile(
    r"(?i)(mot\s+de\s+passe|password|passwd|\bpin\b|code\s+secret|token|api[\s_-]?key|cl[ée]\s+api)"
    r"|\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}\b"                    # IBAN
    r"|\b(?:\d[ -]?){13,19}\b")                                     # card number


def category_of(text: str) -> str:
    return (slugify(str(text or ""))[:40] or "general").replace("-", "_")


def _live(user, entity_id: int):
    now = timezone.now()
    return Memory.objects.filter(entity_id=entity_id, user=user).filter(Q(expires_at__isnull=True)
                                                                         | Q(expires_at__gt=now))


def _expiry(entity_id: int):
    days = int(setting("memory.retention_days", entity_id) or 0)
    return timezone.now() + dt.timedelta(days=days) if days else None


def check_text(*parts: str) -> None:
    """RG13: refuse what looks like a secret."""
    if any(_SECRET.search(p or "") for p in parts):
        raise ValidationError({"content": [_("Secrets, bank or card numbers are never remembered.")]})


# ── Index (level 1) ───────────────────────────────────────────────────────────────────────────
def categories(user, entity_id: int) -> list[tuple[str, int]]:
    rows = _live(user, entity_id).values("category").annotate(n=Count("id")).order_by("-n", "category")
    return [(r["category"], r["n"]) for r in rows]


def index_line(user, entity_id: int) -> str:
    """The only part of the memory sent with every question (RG11)."""
    if not setting("memory.enabled", entity_id):
        return ""
    cats = categories(user, entity_id)[: int(setting("memory.index_categories", entity_id))]
    listing = " ".join(f"{c}({n})" for c, n in cats) or "(empty)"
    return ("Your memory of this user, by category: " + listing + ". Use the `memory` tool: `mem ls <category>` "
            "(titles), `mem find \"words\"`, `mem get <id>` (content); `mem add category=… title=\"…\" "
            "text=\"…\"` to remember a durable fact, preference or decision of the user (never a secret).")


# ── Commands of the memory tool ───────────────────────────────────────────────────────────────
def run(*, user, entity_id: int, command: str) -> str:
    """`mem [ls <cat> | find "words" | get <id> | add k=v… | set <id> k=v… | forget <id>]`, one per line."""
    if not setting("memory.enabled", entity_id):
        return "memory is off"
    outs = []
    lines = [x.strip() for x in str(command).splitlines() if x.strip()][:8]
    for line in lines or ["mem"]:
        try:
            out = _one(user, entity_id, line)
        except (ValueError, ValidationError) as e:
            msg = e.messages[0] if isinstance(e, ValidationError) else str(e)
            out = f"error: {msg}"
        outs.append(out if len(lines) <= 1 else f"$ {line}\n{out}")
    return "\n\n".join(outs)


def _one(user, entity_id: int, line: str) -> str:
    words = shlex.split(line)
    if words and words[0] == "mem":
        words = words[1:]
    verb = words.pop(0).lower() if words else ""
    params = dict(w.split("=", 1) for w in words if "=" in w)
    rest = [w for w in words if "=" not in w]
    limit = int(params.pop("n", 20))
    if verb in ("", "classes", "index"):
        cats = categories(user, entity_id)
        return "\n".join(f"{c}\t{n}" for c, n in cats) or "memory is empty"
    if verb == "ls":
        if not rest:
            raise ValueError("usage: mem ls <category>")
        qs = _live(user, entity_id).filter(category=category_of(rest[0]))[:limit]
        return "\n".join(f"{m.pk}\t{m.kind}\t{m.title}\t{m.updated_at:%Y-%m-%d}" for m in qs) or "no memory here"
    if verb == "find":
        if not rest:
            raise ValueError('usage: mem find "words"')
        return find_text(user, entity_id, rest[0], limit)
    if verb == "get":
        m = _get(user, entity_id, rest)
        Memory.objects.filter(pk=m.pk).update(uses=F("uses") + 1, last_used_at=timezone.now())
        head = f"#{m.pk} [{m.category}/{m.kind}] {m.title}"
        conv = f"\nconversation: #{m.conversation_id}" if m.conversation_id else ""
        return f"{head}\nkeywords: {m.keywords}{conv}\n{m.content}"
    if verb == "add":
        m = remember(user=user, entity_id=entity_id, category=params.get("category", ""),
                     title=params.get("title", ""), content=params.get("text", params.get("content", "")),
                     keywords=params.get("keywords", ""), kind=params.get("kind", "fact"))
        return f"remembered #{m.pk} in {m.category}"
    if verb == "set":
        m = _get(user, entity_id, rest)
        update(m, **{k: v for k, v in params.items() if k in ("category", "title", "text", "keywords", "kind")})
        return f"updated #{m.pk}"
    if verb == "forget":
        m = _get(user, entity_id, rest)
        m.delete()
        return "forgotten"
    raise ValueError("verbs: mem | mem ls <category> | mem find \"words\" | mem get <id> | mem add … | "
                     "mem set <id> … | mem forget <id>")


def _get(user, entity_id: int, rest: list[str]) -> Memory:
    if not rest or not rest[0].lstrip("#").isdigit():
        raise ValueError("give the memory id")
    m = _live(user, entity_id).filter(pk=int(rest[0].lstrip("#"))).first()
    if m is None:
        raise ValueError("no such memory")
    return m


def find_text(user, entity_id: int, text: str, limit: int = 10) -> str:
    """Titles and keywords first, then content; ranked by the number of words found (RG12)."""
    terms = [t for t in re.findall(r"\w{3,}", text.lower())][:6]
    if not terms:
        return "no result"
    q = Q()
    for t in terms:
        q |= Q(title__icontains=t) | Q(keywords__icontains=t) | Q(content__icontains=t)
    scored = []
    for m in _live(user, entity_id).filter(q)[:200]:
        head = f"{m.title} {m.keywords}".lower()
        score = sum(3 for t in terms if t in head) + sum(1 for t in terms if t in m.content.lower())
        scored.append((score, m))
    scored.sort(key=lambda x: (-x[0], -x[1].updated_at.timestamp()))
    return "\n".join(f"{m.pk}\t{m.category}\t{m.title}" for _s, m in scored[:limit]) or "no result"


# ── Writing ───────────────────────────────────────────────────────────────────────────────────
def remember(*, user, entity_id: int, category: str, title: str, content: str = "", keywords: str = "",
             kind: str = "fact", conversation: Conversation | None = None) -> Memory:
    """RG10: one memory; an existing one with the same title in the category is updated, not doubled."""
    title = str(title).strip()[:160]
    if not title:
        raise ValidationError({"title": [_("Give the memory a one-line title.")]})
    check_text(title, content, keywords)
    kind = kind if kind in KINDS else "fact"
    cat = category_of(category)
    m = _live(user, entity_id).filter(category=cat, title__iexact=title).first()
    if m is None:
        limit = int(setting("memory.max_per_user", entity_id))
        if _live(user, entity_id).count() >= limit:
            raise ValidationError({"content": [_("Memory is full: forget old memories first.")]})
        m = Memory(entity_id=entity_id, user=user, category=cat, title=title)
    m.kind, m.content, m.keywords = kind, str(content)[:4000], str(keywords)[:300]
    m.conversation = conversation or m.conversation
    m.expires_at = _expiry(entity_id)
    m.save()
    return m


def update(m: Memory, **fields) -> Memory:
    if "text" in fields:
        fields["content"] = fields.pop("text")
    check_text(*(str(v) for v in fields.values()))
    for k, v in fields.items():
        setattr(m, k, category_of(v) if k == "category" else (v if k != "kind" or v in KINDS else m.kind))
    m.save()
    return m


# ── Summing up a conversation (RG14) ──────────────────────────────────────────────────────────
SUMMARY_PROMPT = (
    "Sum up this conversation for the assistant's memory of the user. Answer with these lines only:\n"
    "category: <one or two words, the subject (e.g. archives, meetings, budget)>\n"
    "title: <the conversation in at most 80 characters>\n"
    "summary: <at most 400 characters: what was asked, done, decided, still to do, with @module/resource/id>\n"
    "memory: <kind> | <category> | <title> | <content>\n"
    "The `memory` lines (0 to 5) keep only durable facts, preferences, decisions or work in progress about the "
    "user's job. kind is fact, preference, decision or task. Never write a secret, password or bank number.")


def transcript(conv: Conversation, size: int = 6000) -> str:
    rows = [f"{m.role}: {m.content[:600]}" for m in conv.messages.all() if m.role in ("user", "assistant")
            and m.content]
    text = "\n".join(rows)
    return text[-size:]


def parse_summary(text: str) -> dict:
    out: dict = {"category": "", "title": "", "summary": "", "memories": []}
    for raw in text.splitlines():
        key, _sep, value = raw.partition(":")
        key, value = key.strip().lower(), value.strip()
        if key in ("category", "title", "summary") and value:
            out[key] = value
        elif key == "memory" and value.count("|") >= 3:
            kind, cat, title, content = (x.strip() for x in value.split("|", 3))
            out["memories"].append({"kind": kind, "category": cat, "title": title, "content": content})
    return out


def summarize(conv: Conversation) -> bool:
    """One short call to the model (profile « summarize »), then the summary and the memories are filed."""
    from . import services as svc
    if not setting("memory.enabled", conv.entity_id) or not setting("memory.auto", conv.entity_id):
        return False
    text = transcript(conv)
    if text.count("\nuser:") + text.startswith("user:") < 1 or len(text) < 40:
        return False
    try:
        profile = svc._profile(conv.entity_id, "summarize")
        if profile.model_id is None and profile.fallback_model_id is None:   # only « chat » configured: use it
            profile = svc._profile(conv.entity_id, "chat")
        result, _model = svc.call_model(user=conv.user, entity_id=conv.entity_id, profile=profile, tools=None,
                                        messages=[{"role": "system", "content": SUMMARY_PROMPT},
                                                  {"role": "user", "content": text}])
    except (svc.AiError, ValidationError):
        return False
    data = parse_summary(result.text)
    conv.category = category_of(data["category"] or conv.category or "general")
    conv.summary = data["summary"][:1000]
    if data["title"] and not conv.origin:
        conv.title = data["title"][:200]
    conv.summarized_at = timezone.now()
    # update(), not save(): the conversation must not look changed after its own summary
    Conversation.objects.filter(pk=conv.pk).update(category=conv.category, summary=conv.summary, title=conv.title,
                                                   summarized_at=conv.summarized_at)
    if conv.summary:
        try:
            remember(user=conv.user, entity_id=conv.entity_id, category=conv.category, kind="conversation",
                     title=(conv.title or conv.summary)[:160], content=conv.summary, conversation=conv)
        except ValidationError:
            pass
    for item in data["memories"][:5]:
        try:
            remember(user=conv.user, entity_id=conv.entity_id, category=item["category"] or conv.category,
                     title=item["title"], content=item["content"], kind=item["kind"], conversation=conv)
        except ValidationError:
            continue
    return True


def summarize_idle(now: dt.datetime | None = None) -> int:
    """Scheduled: conversations left for P minutes and changed since their last summary."""
    now = now or timezone.now()
    done = 0
    for conv in Conversation.objects.filter(updated_at__lt=now - dt.timedelta(minutes=5)).filter(
            Q(summarized_at__isnull=True) | Q(summarized_at__lt=F("updated_at")))[:200]:
        idle = int(setting("memory.idle_minutes", conv.entity_id))
        if conv.updated_at < now - dt.timedelta(minutes=idle):
            done += summarize(conv)
    return done


def purge(now: dt.datetime | None = None) -> int:
    return Memory.objects.filter(expires_at__lt=now or timezone.now()).delete()[0]
