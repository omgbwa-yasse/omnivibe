"""API and generic screens of module 138 (/apps/webmail). Every list is limited to the accounts the user owns,
reads as a delegate, or sees with `view_all` (RG03). The password is written by an action, never read (RG02)."""

from dataclasses import dataclass

from omni.core.permissions import accessible_entities
from omni.vertical import REGISTRY, VResource

from . import (
    dashboard,  # noqa: F401  (indicators)
    i18n,  # noqa: F401  (French labels)
)
from . import services as s
from .models import (
    Attachment,
    Delegate,
    Duplicate,
    EmailAccount,
    EmailMessage,
    EmailTag,
    MailFolder,
    MessageTag,
    SortRule,
    SyncRun,
    Thread,
)
from .workflows import account_flow

M = "webmail"
BASE = ["id", "entity_id"]
R = []


@dataclass(kw_only=True)
class BoxResource(VResource):
    """`box` = lookup from the model to its account ("" = the account itself, None = no scoping)."""
    box: str | None = "account"

    def queryset(self, request):
        qs = super().queryset(request)
        if self.box is None:
            return qs
        ids = list(accessible_entities(request.user).values_list("id", flat=True))
        mine = s.readable_accounts(request.user, ids)
        return qs.filter(pk__in=mine) if self.box == "" else qs.filter(**{f"{self.box}__in": mine})


def res(model, slug, label, group, fields, writable=(), box="account", **kw):
    kw.setdefault("filters", set())
    R.append(BoxResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                         fields=[*BASE, *fields], writable=list(writable), box=box, **kw))


MAIL, BOXES, SORT = "Messagerie", "Comptes", "Tri"

MSG_W = ["account_id", "folder_id", "subject", "to", "cc", "bcc", "body_text", "in_reply_to", "is_read",
         "is_flagged"]
res(EmailMessage, "messages", "E-mails", MAIL,
    [*MSG_W, "thread_id", "incoming", "message_id", "from_name", "from_address", "body_html", "sent_at", "size",
     "is_answered", "has_attachments", "status", "status_reason", "attempts", "next_attempt_at"], MSG_W,
    before_save=s.message_rules, ordering="-sent_at",
    filters={"account_id", "folder_id", "thread_id", "status", "is_read", "is_flagged", "incoming",
             "has_attachments", "from_address"},
    actions={"send": s.send, "reply": s.reply, "forward": s.forward, "mark_read": s.mark_read,
             "mark_unread": s.mark_unread, "flag": s.flag, "move": s.move, "tag": s.tag})
res(Thread, "threads", "Conversations", MAIL, ["account_id", "subject", "message_count", "last_at"], [],
    ordering="-last_at", filters={"account_id"})
res(Attachment, "attachments", "Pièces jointes", MAIL,
    ["message_id", "file", "filename", "content_type", "size", "sha256"], ["message_id", "file", "filename"],
    box="message__account", before_save=s.child_rules, filters={"message_id"})
res(MessageTag, "message-tags", "Étiquettes posées", MAIL, ["message_id", "tag_id"], [],
    box="message__account", filters={"message_id", "tag_id"})
res(Duplicate, "duplicates", "Doublons", MAIL,
    ["account_id", "existing_id", "folder_id", "incoming_uid", "incoming_message_id", "subject", "from_address",
     "received_at", "reason", "status", "status_reason", "resolved_by_id", "resolved_at"], [],
    filters={"account_id", "status"}, actions={"import_anyway": s.import_anyway, "ignore": s.ignore})

ACC_W = ["name", "address", "display_name", "shared", "imap_host", "imap_port", "imap_security", "smtp_host",
         "smtp_port", "smtp_security", "username", "signature", "folders_synced", "leave_on_server"]
res(EmailAccount, "accounts", "Comptes de messagerie", BOXES,
    ["number", *ACC_W, "owner_id", "last_synced_at", "last_sync_error", "status", "status_reason"], ACC_W, box="",
    workflow=account_flow, validate=s.validate_account, before_save=s.account_rules, ordering="name",
    numbering={"setting": "numbering.pattern", "name": "account"}, filters={"status", "owner_id", "shared"},
    actions={"set_password": s.set_password, "test_connection": s.test_connection, "sync_now": s.sync_now},
    action_perms=("view_all", "manage_account"))
res(Delegate, "delegates", "Délégués", BOXES, ["account_id", "user_id", "can_send"],
    ["account_id", "user_id", "can_send"], before_save=s.child_rules, filters={"account_id", "user_id"})
res(MailFolder, "folders", "Dossiers", BOXES, ["account_id", "name", "kind", "remote_name", "last_uid", "unread"],
    ["account_id", "name", "kind", "remote_name"], before_save=s.child_rules, filters={"account_id", "kind"})
res(SyncRun, "sync-runs", "Synchronisations", BOXES,
    ["account_id", "started_at", "imported", "duplicates", "sent", "ok", "error"], [], ordering="-id",
    filters={"account_id", "ok"})

RULE_W = ["account_id", "name", "field", "contains", "move_to_id", "add_tag_id", "mark_read", "stop", "order",
          "is_active"]
res(SortRule, "rules", "Règles de tri", SORT, [*RULE_W, "hits"], RULE_W, before_save=s.child_rules,
    ordering="order", filters={"account_id", "is_active"})
res(EmailTag, "tags", "Étiquettes", SORT, ["code", "name", "order", "is_active", "color"],
    ["code", "name", "order", "is_active", "color"], box=None, ordering="order")

urlpatterns = [u for r in R for u in r.urls()]
assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("webmail", "messages", "threads", "attachments")
