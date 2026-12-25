"""Tagging the AI in a conversation between colleagues (docs/04-mentions.md, RG09–RG13).

Someone writes « @IA prépare une rencontre suite à cette réunion » in a chat channel, a workplace conversation
or the notes of any record. The AI reads that thread, acts **with the rights of the person who tagged it**
(every change waits for that person's confirmation), and answers in the thread — or privately when the answer
touches a module some participants cannot see. A source is a small adapter: read the thread, list its
participants, post a reply."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.activation import is_enabled
from omni.core.permissions import PermissionDenied, has_perm

from .models import MentionJob
from .services import setting, visible

M = "ai_gateway"
BOT_PREFIX = "omni-ai-"


# ── The AI's account (signs its replies; holds no right of its own) ───────────────────────────
def bot(entity_id: int):
    User = get_user_model()
    user, created = User.objects.get_or_create(username=f"{BOT_PREFIX}{entity_id}",
                                               defaults={"first_name": "Assistant", "last_name": "IA"})
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    return user


def is_bot(user_or_id) -> bool:
    if user_or_id is None:
        return False
    if isinstance(user_or_id, int):
        return get_user_model().objects.filter(pk=user_or_id, username__startswith=BOT_PREFIX).exists()
    return str(getattr(user_or_id, "username", "")).startswith(BOT_PREFIX)


def handle_re(entity_id: int) -> re.Pattern:
    names = {"IA", "AI", str(setting("mention_handle", entity_id) or "IA").strip().lstrip("@")}
    return re.compile(r"(?<![\w@])@(" + "|".join(re.escape(n) for n in names if n) + r")\b", re.I)


# Other handles that call the AI in a thread (add-on ai_agents): (author_id, entity_id, text) -> bool.
TAGGERS: list = []


def tags_ai(text: str, entity_id: int, author_id: int | None = None) -> bool:
    if not text:
        return False
    return bool(handle_re(entity_id).search(text)) or any(t(author_id, entity_id, text) for t in TAGGERS)


def _name(user) -> str:
    return (user.get_full_name() or user.get_username()) if user else "?"


# ── Sources ───────────────────────────────────────────────────────────────────────────────────
@dataclass
class Source:
    name: str
    context: Callable[[MentionJob, int], str]          # the thread, oldest first
    participants: Callable[[MentionJob], set[int]]
    reply: Callable[[MentionJob, str], None]
    react: Callable[[MentionJob, str, bool], None] = lambda job, emoji, on: None


def _chat_message(job):
    from modules.chat.models import Message
    return Message.objects.select_related("channel").get(pk=job.ref["message_id"])


def _chat_context(job, n):
    from modules.chat.models import Message
    msg = _chat_message(job)
    root = msg.parent or msg
    if msg.parent_id:
        rows = [root, *root.replies.filter(deleted_at__isnull=True).order_by("created_at")[:n]]
    else:
        rows = list(Message.objects.filter(channel=msg.channel, parent__isnull=True, deleted_at__isnull=True,
                                           hidden_at__isnull=True, created_at__lte=msg.created_at)
                    .select_related("author").order_by("-created_at")[:n])[::-1]
    return "\n".join(f"{_name(m.author)}: {m.body[:500]}" for m in rows)


def _chat_participants(job):
    from modules.chat.models import ChannelMember
    return set(ChannelMember.objects.filter(channel_id=job.ref["channel_id"], archived_at__isnull=True)
               .values_list("user_id", flat=True)[:1000])


def _chat_reply(job, text):
    from modules.chat.models import ChannelMember, Message
    msg = _chat_message(job)
    b = bot(job.entity_id)
    ChannelMember.objects.get_or_create(entity_id=job.entity_id, channel=msg.channel, user=b,
                                        defaults={"created_by": b})
    Message.objects.create(entity_id=job.entity_id, channel=msg.channel, parent=msg.parent or msg, author=b,
                           body=text, mentions=[job.author_id], created_by=b, updated_by=b)


def _chat_react(job, emoji, on):
    from modules.chat.models import Reaction
    b = bot(job.entity_id)
    qs = Reaction.objects.filter(message_id=job.ref["message_id"], user=b, emoji=emoji)
    if on and not qs.exists():
        Reaction.objects.create(entity_id=job.entity_id, message_id=job.ref["message_id"], user=b, emoji=emoji,
                                created_by=b)
    elif not on:
        qs.delete()


def _wp_context(job, n):
    from modules.workplaces.models import Message
    rows = list(Message.objects.filter(conversation_id=job.ref["conversation_id"], pk__lte=job.ref["message_id"])
                .select_related("author").order_by("-created_at")[:n])[::-1]
    return "\n".join(f"{_name(m.author)}: {m.body[:500]}" for m in rows)


def _wp_participants(job):
    from modules.workplaces.models import Conversation, Member
    c = Conversation.objects.get(pk=job.ref["conversation_id"])
    if c.kind == "channel":
        return set(Member.objects.filter(workplace_id=c.workplace_id, is_active=True)
                   .values_list("user_id", flat=True)[:1000])
    return set(c.participants.values_list("user_id", flat=True))


def _wp_reply(job, text):
    from modules.workplaces.models import Message
    b = bot(job.entity_id)
    Message.objects.create(entity_id=job.entity_id, conversation_id=job.ref["conversation_id"], author=b, body=text,
                           mentions=[job.author_id], created_by=b, updated_by=b)


def _record(job):
    from omni.vertical import REGISTRY
    r = next(x for x in REGISTRY.get(job.ref["module"], []) if x.endpoint == job.ref["endpoint"])
    return r, r.model.objects.get(pk=job.ref["pk"])


def _notes(job):
    from omni.core.models import AuditLog
    return AuditLog.objects.filter(object_type=job.ref["object_type"], object_id=str(job.ref["pk"]))


def _notes_context(job, n):
    r, obj = _record(job)
    rows = list(_notes(job).filter(action="note").select_related("actor").order_by("-at")[:n])[::-1]
    head = f"record: @{r.endpoint}/{obj.pk} — {obj}"
    return head + "\n" + "\n".join(f"{_name(a.actor)}: {str((a.data or {}).get('text', ''))[:500]}" for a in rows)


def _notes_participants(job):
    return set(_notes(job).exclude(actor__isnull=True).values_list("actor_id", flat=True).distinct()[:1000])


def _notes_reply(job, text):
    from omni.core import audit
    _r, obj = _record(job)
    audit.log(actor=bot(job.entity_id), action="note", obj=obj, data={"text": text[:4000], "ai": True})


SOURCES = {
    "chat": Source("chat", _chat_context, _chat_participants, _chat_reply, _chat_react),
    "workplaces": Source("workplaces", _wp_context, _wp_participants, _wp_reply),
    "notes": Source("notes", _notes_context, _notes_participants, _notes_reply),
}


# ── From a message to a job ───────────────────────────────────────────────────────────────────
def queue(*, source: str, entity_id: int, author_id: int, text: str, ref: dict, label: str, link: str) -> None:
    """Called by the source handlers once the message is saved. The AI works after the commit, in a task."""
    if not entity_id or not author_id or is_bot(author_id) or not tags_ai(text, entity_id, author_id):
        return
    if not is_enabled(M, entity_id) or not setting("mentions_enabled", entity_id):
        return
    allowed = {s.strip() for s in str(setting("mention_sources", entity_id)).split(",")}
    if source not in allowed:
        return
    job = MentionJob.objects.create(entity_id=entity_id, author_id=author_id, source=source, ref=ref,
                                    label=label[:200], link=link[:300], request=text[:4000])

    def start():
        from .tasks import handle_mention
        handle_mention.delay(job.pk)
    transaction.on_commit(start)


def on_chat(event: str, payload: dict) -> None:
    from modules.chat.models import Message
    msg = Message.objects.filter(pk=payload.get("id")).select_related("channel").first()
    if msg is None:
        return
    c = msg.channel
    label = f"#{c.name}" if c.name else _("discussion")
    queue(source="chat", entity_id=msg.entity_id, author_id=msg.author_id, text=msg.body,
          ref={"message_id": msg.pk, "channel_id": c.pk}, label=label, link=f"/chat?channel={c.pk}")


def on_workplaces(event: str, payload: dict) -> None:
    from modules.workplaces.models import Message
    msg = Message.objects.filter(pk=payload.get("message_id")).select_related("conversation__workplace").first()
    if msg is None:
        return
    c = msg.conversation
    queue(source="workplaces", entity_id=msg.entity_id, author_id=msg.author_id, text=msg.body,
          ref={"message_id": msg.pk, "conversation_id": c.pk},
          label=f"{c.workplace.name} — {c.name or _('discussion')}",
          link=f"/apps/workplaces/conversations/{c.pk}")


def on_note(sender, resource, obj, actor, text, **kw) -> None:
    meta = obj._meta
    queue(source="notes", entity_id=getattr(obj, "entity_id", 0), author_id=getattr(actor, "pk", None), text=text,
          ref={"module": resource.module, "endpoint": resource.endpoint, "pk": obj.pk,
               "object_type": f"{meta.app_label.removeprefix('omni_')}.{meta.model_name}"},
          label=f"{resource.label} — {obj}", link=f"/apps/{resource.module}/{resource.endpoint.split('/', 1)[1]}"
          f"/{obj.pk}")


# ── Running a job (task) ──────────────────────────────────────────────────────────────────────
PROMPT = (
    "[page: {link}]\n"
    "{author} tagged you in « {label} ». The conversation, oldest first:\n{context}\n---\n"
    "Request of {author}: {request}\n"
    "Do what is asked with your tools (each change waits for {author}'s confirmation). Then answer for the "
    "conversation in 1 to 5 short lines, citing what you prepared as @module/resource/id.")


def _fail(job: MentionJob, source: Source, message: str) -> None:
    job.status, job.error, job.done_at = MentionJob.Status.FAILED, message[:500], timezone.now()
    job.save(update_fields=["status", "error", "done_at"])
    source.react(job, "⏳", False)
    source.reply(job, f"@{job.author.get_username()} {message}")


def run(job_id: int) -> None:
    from modules.ai_assistant import permissions as ai_perms
    from modules.ai_assistant import services as svc
    from modules.ai_assistant.models import Conversation

    job = MentionJob.objects.select_related("author").filter(pk=job_id, status=MentionJob.Status.QUEUED).first()
    if job is None:
        return
    source = SOURCES[job.source]
    author = job.author
    if not (has_perm(author, ai_perms.USE, entity_id=job.entity_id)
            and has_perm(author, "ai_shell.use_console", entity_id=job.entity_id)):
        return _fail(job, source, _("you are not allowed to use the AI assistant here."))
    today = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if MentionJob.objects.filter(entity_id=job.entity_id, author=author, created_at__gte=today).count() \
            > int(setting("mention_daily", job.entity_id)):
        return _fail(job, source, _("you reached today's number of requests to the AI."))
    source.react(job, "⏳", True)
    conv = Conversation.objects.create(entity_id=job.entity_id, user=author, profile_code="chat",
                                       title=f"@IA · {job.label}"[:200],
                                       origin={"job": job.pk, "source": job.source, "label": job.label,
                                               "link": job.link})
    job.conversation, job.status = conv, MentionJob.Status.RUNNING
    job.save(update_fields=["conversation", "status"])
    request = handle_re(job.entity_id).sub("", job.request).strip()
    text = PROMPT.format(link=job.link, author=_name(author), label=job.label, request=request,
                         context=source.context(job, int(setting("context_messages", job.entity_id))))
    try:
        svc.send_message(user=author, conversation=conv, text=text)       # on_answer() replies in the thread
    except (svc.AiError, ValidationError, PermissionDenied) as e:
        msg = e.messages[0] if isinstance(e, ValidationError) else str(e)
        _fail(job, source, _("the AI could not answer: %(e)s") % {"e": msg})


def touched_modules(conv) -> set[str]:
    """Modules the AI read or changed in this conversation (to decide whether the reply may be public)."""
    from modules.ai_shell import engine
    out: set[str] = set()
    for call in conv.tool_calls.all():
        for line in str((call.arguments or {}).get("command", "")).splitlines():
            try:
                cmd = engine.parse(line)
            except engine.CommandError:
                continue
            if cmd.verb == "call":
                out.add(engine.CATALOG.module_of_path(cmd.target))
            elif cmd.target and cmd.verb not in ("help", "find"):
                out.add(cmd.module)
    return {m for m in out if m}


def on_answer(conv) -> None:
    """Hook of module 8, after each answer of a conversation born from a mention."""
    from modules.ai_assistant.models import ToolCall
    job = MentionJob.objects.select_related("author").filter(pk=(conv.origin or {}).get("job")).first()
    if job is None or job.status in (MentionJob.Status.DONE, MentionJob.Status.FAILED):
        return
    source = SOURCES[job.source]
    panel = f"{job.link}{'&' if '?' in job.link else '?'}ai={conv.pk}"
    if conv.tool_calls.filter(status=ToolCall.Status.PENDING).exists():
        if job.status != MentionJob.Status.WAITING:
            job.status = MentionJob.Status.WAITING
            job.save(update_fields=["status"])
            source.reply(job, _("@%(u)s I prepared it: confirm it in your assistant (%(link)s).")
                         % {"u": job.author.get_username(), "link": panel})
            _notify(job, _("The AI waits for your confirmation"), panel)
        return
    answer = conv.messages.filter(role="assistant").exclude(content="").last()
    text = answer.content.strip() if answer else _("Done.")
    others = source.participants(job) - {job.author_id, bot(job.entity_id).pk}
    users = get_user_model().objects.filter(pk__in=others, is_active=True)
    hidden = [m for m in touched_modules(conv) if any(not visible(u, m, job.entity_id) for u in users)]
    job.private = bool(hidden)
    if job.private:                                                           # RG12
        source.reply(job, _("@%(u)s I sent you my answer privately (it uses data others here cannot see).")
                     % {"u": job.author.get_username()})
        _notify(job, text[:200], panel)
    else:
        source.reply(job, text)
    source.react(job, "⏳", False)
    source.react(job, "✅", True)
    job.status, job.reply, job.done_at = MentionJob.Status.DONE, text[:4000], timezone.now()
    job.save(update_fields=["status", "reply", "done_at", "private"])


def _notify(job: MentionJob, title: str, link: str) -> None:
    try:
        from modules.notifications.rules import Rule
        from modules.notifications.services import deliver
    except ImportError:
        return
    if not is_enabled("notifications", job.entity_id):
        return
    rule = Rule("ai_mention", "ai_gateway.mention", lambda p: [p["user_id"]], lambda p: p["title"],
                lambda p: p["link"], "ai_gateway.mentionjob", "id")
    deliver(rule=rule, payload={"id": job.pk, "entity_id": job.entity_id, "actor_id": None,
                                "user_id": job.author_id, "title": f"@IA · {title}", "link": link})
