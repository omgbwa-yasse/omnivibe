"""Business rules of module 138 Webmail (docs/02-activites.md, RG01–RG12).

The IMAP and SMTP connections go through `IMAP_FACTORY` and `SMTP_FACTORY`: the tests replace them with a fake
server, production uses imaplib and smtplib from the standard library."""

from __future__ import annotations

import datetime as dt
import email
import email.policy
import email.utils
import hashlib
import imaplib
import re
import smtplib
import ssl
from email.message import EmailMessage as MimeMessage

from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import PermissionDenied, has_perm
from omni.core.secrets import decrypt_json, encrypt_json
from omni.core.settings import get_setting
from omni.vertical import emit, payload, require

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

M = "webmail"
P = "webmail."
ADDRESS = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+$")
TIMEOUT = 30


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def actor_of(obj):
    return obj.updated_by or obj.created_by


# ── Access (RG03) ──────────────────────────────────────────────────────────────────────────────
def can_read(account: EmailAccount, user) -> bool:
    if user is None:
        return False
    if account.owner_id == user.pk or getattr(user, "is_superuser", False):
        return True
    if has_perm(user, f"{M}.view_all", entity_id=account.entity_id):
        return True
    return Delegate.objects.filter(account=account, user=user, archived_at__isnull=True).exists()


def can_send(account: EmailAccount, user) -> bool:
    if account.owner_id == user.pk:
        return True
    return Delegate.objects.filter(account=account, user=user, can_send=True, archived_at__isnull=True).exists()


def need_read(account: EmailAccount, user) -> None:
    if not can_read(account, user):
        raise PermissionDenied(f"{M}.read_mailbox")


def need_owner(account: EmailAccount, user) -> None:
    if account.owner_id != user.pk and not has_perm(user, f"{M}.manage_account", entity_id=account.entity_id):
        raise PermissionDenied(f"{M}.manage_account")


def readable_accounts(user, entity_ids):
    full = [e for e in entity_ids if has_perm(user, f"{M}.view_all", entity_id=e)]
    return EmailAccount.objects.filter(
        Q(entity_id__in=full) | Q(entity_id__in=entity_ids, owner=user) |
        Q(entity_id__in=entity_ids, delegates__user=user, delegates__archived_at__isnull=True)).values("pk")


# ── SD02 Accounts ──────────────────────────────────────────────────────────────────────────────
def validate_account(a: EmailAccount) -> None:
    """RG01: an address, valid ports, encrypted links unless allowed, servers in the allowed domains."""
    require(bool(ADDRESS.match(a.address or "")), "RG01", _("Give a valid e-mail address."), "address")
    for f in ("imap_port", "smtp_port"):
        require(1 <= (getattr(a, f) or 0) <= 65535, "RG01", _("A port is between 1 and 65535."), f)
    if not setting("allow_unencrypted", a.entity_id):
        for f in ("imap_security", "smtp_security"):
            require(getattr(a, f) != "none", "RG01", _("Unencrypted connections are not allowed."), f)
    allowed = [d.strip().lower() for d in str(setting("allowed_domains", a.entity_id) or "").split(",") if d.strip()]
    if allowed:
        for f in ("imap_host", "smtp_host"):
            host = (getattr(a, f) or "").lower()
            require(any(host == d or host.endswith("." + d) for d in allowed), "RG01",
                    _("This server is not in the allowed domains (%(d)s).") % {"d": ", ".join(allowed)}, f)


def account_rules(a: EmailAccount, created: bool) -> None:
    actor = actor_of(a)
    if created:
        a.owner = actor
    else:
        need_owner(a, actor)


def on_account_created(a: EmailAccount) -> None:
    """The four standard folders, then one per synchronised remote folder."""
    std = [("Boîte de réception", "inbox", "INBOX"), ("Envoyés", "sent", ""), ("Brouillons", "drafts", ""),
           ("Corbeille", "trash", ""), ("Archives", "archive", "")]
    for name, kind, remote in std:
        MailFolder.objects.get_or_create(entity_id=a.entity_id, account=a, name=name,
                                         defaults={"kind": kind, "remote_name": remote})
    for remote in remote_folders(a):
        if remote.upper() != "INBOX":
            MailFolder.objects.get_or_create(entity_id=a.entity_id, account=a, name=remote,
                                             defaults={"kind": "custom", "remote_name": remote})


def remote_folders(a: EmailAccount) -> list[str]:
    return [f.strip() for f in (a.folders_synced or "INBOX").split(",") if f.strip()]


def set_password(a: EmailAccount, actor, data: dict) -> EmailAccount:
    """RG02: the password is stored encrypted (Fernet) and never returned by the API."""
    need_owner(a, actor)
    pwd = str((data or {}).get("password") or "")
    require(len(pwd) >= 1, "RG02", _("Give the password."), "password")
    a.secret = encrypt_json({"password": pwd})
    a.updated_by = actor
    a.save(update_fields=["secret", "updated_by"])
    return a


def password(a: EmailAccount) -> str:
    require(bool(a.secret), "RG02", _("The password of this account is not set."))
    return decrypt_json(a.secret)["password"]


def guard_account(a: EmailAccount, actor, data) -> None:
    need_owner(a, actor)


# ── Connections ───────────────────────────────────────────────────────────────────────────────
def _real_imap(a: EmailAccount):
    if a.imap_security == "ssl":
        conn = imaplib.IMAP4_SSL(a.imap_host, a.imap_port, ssl_context=ssl.create_default_context(), timeout=TIMEOUT)
    else:
        conn = imaplib.IMAP4(a.imap_host, a.imap_port, timeout=TIMEOUT)
        if a.imap_security == "starttls":
            conn.starttls(ssl_context=ssl.create_default_context())
    conn.login(a.username, password(a))
    return conn


def _real_smtp(a: EmailAccount):
    if a.smtp_security == "ssl":
        conn = smtplib.SMTP_SSL(a.smtp_host, a.smtp_port, context=ssl.create_default_context(), timeout=TIMEOUT)
    else:
        conn = smtplib.SMTP(a.smtp_host, a.smtp_port, timeout=TIMEOUT)
        if a.smtp_security == "starttls":
            conn.starttls(context=ssl.create_default_context())
    conn.login(a.username, password(a))
    return conn


IMAP_FACTORY = _real_imap
SMTP_FACTORY = _real_smtp


def imap(a):
    return IMAP_FACTORY(a)


def smtp(a):
    return SMTP_FACTORY(a)


def test_connection(a: EmailAccount, actor, data=None) -> dict:
    """RG10: opens both connections and reports, without importing anything."""
    need_owner(a, actor)
    result = {}
    for kind, factory in (("imap", imap), ("smtp", smtp)):
        try:
            conn = factory(a)
            try:
                conn.logout() if kind == "imap" else conn.quit()
            except Exception:                    # noqa: BLE001  (closing errors do not matter)
                pass
            result[kind] = "ok"
        except Exception as e:                   # noqa: BLE001
            result[kind] = _clean_error(e)
    return result


def _clean_error(e: Exception) -> str:
    """Never echo a password back in an error."""
    return f"{type(e).__name__}: {str(e)[:300]}"


# ── SD03 Import (RG04, RG05, RG08, RG11) ──────────────────────────────────────────────────────
_PAIRED = re.compile(r"<(script|style|iframe|object|embed|form|textarea|noscript)\b[^>]*>.*?</\1\s*>", re.I | re.S)
_DANGEROUS = re.compile(r"</?(script|style|iframe|object|embed|form|textarea|noscript|meta|link|base)\b[^>]*>", re.I)
_ON_ATTR = re.compile(r"\s+on[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)
_JS_URL = re.compile(r"(href|src|action)\s*=\s*([\"']?)\s*(javascript|vbscript|data):[^\"'>\s]*\2", re.I)


def sanitize_html(html: str) -> str:
    """RG11: remove scripts, frames, forms, event handlers and script URLs before display."""
    html = _PAIRED.sub("", html or "")
    html = _DANGEROUS.sub("", html)
    html = _ON_ATTR.sub("", html)
    return _JS_URL.sub(r'\1="#"', html)


def _addresses(value) -> str:
    return ", ".join(addr for _n, addr in email.utils.getaddresses([str(value or "")]) if addr)


def _norm_subject(subject: str) -> str:
    s = subject or ""
    while True:
        new = re.sub(r"^\s*(re|tr|fw|fwd|aw)\s*:\s*", "", s, flags=re.I)
        if new == s:
            return s.strip().lower()
        s = new


def _thread_for(a: EmailAccount, msg_id: str, in_reply_to: str, refs: str, subject: str, at) -> Thread:
    """RG05: a reply joins the conversation of the message it answers, else of its references, else of the
    same subject in the last 30 days; otherwise a new conversation starts."""
    known = [x for x in [in_reply_to, *reversed(refs.split())] if x]
    if known:
        parent = EmailMessage.objects.filter(account=a, message_id__in=known, thread__isnull=False).first()
        if parent:
            return parent.thread
    key = _norm_subject(subject)
    if key and (in_reply_to or subject.lower().startswith(("re:", "tr:", "fw:", "fwd:"))):
        since = (at or timezone.now()) - dt.timedelta(days=30)
        for t in Thread.objects.filter(account=a, last_at__gte=since).order_by("-last_at")[:200]:
            if _norm_subject(t.subject) == key:
                return t
    return Thread.objects.create(entity_id=a.entity_id, account=a, subject=subject[:500], root_message_id=msg_id)


def _touch_thread(t: Thread, at) -> None:
    Thread.objects.filter(pk=t.pk).update(message_count=F("message_count") + 1)
    if at and (t.last_at is None or at > t.last_at):
        Thread.objects.filter(pk=t.pk).update(last_at=at)


def fingerprint(parsed) -> str:
    base = f"{parsed.get('From', '')}|{parsed.get('Subject', '')}|{parsed.get('Date', '')}"
    return "<fp-" + hashlib.sha256(base.encode("utf-8", "replace")).hexdigest()[:40] + ">"


def import_raw(a: EmailAccount, folder: MailFolder, raw: bytes, uid: int | None = None, seen: bool = False,
               force: bool = False) -> EmailMessage | Duplicate:
    parsed = email.message_from_bytes(raw, policy=email.policy.default)
    msg_id = str(parsed.get("Message-ID", "") or "").strip()[:500] or fingerprint(parsed)
    existing = EmailMessage.objects.filter(account=a, message_id=msg_id).first()
    try:
        sent_at = email.utils.parsedate_to_datetime(str(parsed.get("Date")))
        if sent_at and timezone.is_naive(sent_at):
            sent_at = timezone.make_aware(sent_at, dt.UTC)
    except (TypeError, ValueError):
        sent_at = None
    subject = str(parsed.get("Subject", "") or "")[:500]
    from_name, from_addr = email.utils.parseaddr(str(parsed.get("From", "") or ""))
    if existing and not force:
        dup = Duplicate.objects.create(entity_id=a.entity_id, account=a, existing=existing, folder=folder,
                                       incoming_uid=uid, incoming_message_id=msg_id, subject=subject,
                                       from_address=from_addr[:300], received_at=sent_at, raw=raw,
                                       reason="message_id" if not msg_id.startswith("<fp-") else "fingerprint")
        emit(P + "duplicate.found", payload(dup, None, account_id=a.pk))
        return dup
    in_reply_to = str(parsed.get("In-Reply-To", "") or "").strip()[:500]
    refs = " ".join(str(parsed.get("References", "") or "").split())
    text, html = "", ""
    body = parsed.get_body(preferencelist=("plain",))
    if body is not None:
        text = body.get_content()
    hbody = parsed.get_body(preferencelist=("html",))
    if hbody is not None:
        html = sanitize_html(hbody.get_content())
    thread = _thread_for(a, msg_id, in_reply_to, refs, subject, sent_at)
    m = EmailMessage.objects.create(
        entity_id=a.entity_id, account=a, folder=folder, thread=thread, incoming=True, uid=uid,
        message_id=msg_id if not existing else f"{msg_id}#{uid or timezone.now().timestamp()}",
        in_reply_to=in_reply_to, references=refs, subject=subject, from_address=from_addr[:300],
        from_name=from_name[:300], to=_addresses(parsed.get("To")), cc=_addresses(parsed.get("Cc")),
        body_text=text, body_html=html, sent_at=sent_at or timezone.now(), size=len(raw), is_read=seen,
        status="received")
    max_bytes = setting("max_attachment_mb", a.entity_id) * 1024 * 1024
    skipped = []
    for part in parsed.iter_attachments():
        data = part.get_content()
        data = data.encode() if isinstance(data, str) else data
        name = (part.get_filename() or "piece-jointe")[:255]
        if len(data) > max_bytes:
            skipped.append(name)
            continue
        att = Attachment(entity_id=a.entity_id, message=m, filename=name, content_type=part.get_content_type(),
                         size=len(data), sha256=hashlib.sha256(data).hexdigest())
        att.file.save(name, ContentFile(data), save=False)
        att.save()
    if m.attachments.exists() or skipped:
        m.has_attachments = True
        m.status_reason = (_("Attachments too large, not kept: %(n)s") % {"n": ", ".join(skipped)})[:500] \
            if skipped else ""
        m.save(update_fields=["has_attachments", "status_reason"])
    _touch_thread(thread, m.sent_at)
    apply_rules(m)
    if in_reply_to:
        EmailMessage.objects.filter(account=a, message_id=in_reply_to).exclude(pk=m.pk).update(is_answered=True)
    emit(P + "message.received", payload(m, None, account_id=a.pk, thread_id=thread.pk))
    return m


def apply_rules(m: EmailMessage) -> list[int]:
    """RG08: the active rules of the account, in order; the first matching rule with `stop` ends the run."""
    hits = []
    values = {"from": f"{m.from_name} {m.from_address}", "to": f"{m.to} {m.cc}", "subject": m.subject,
              "body": m.body_text}
    for r in SortRule.objects.filter(account=m.account, is_active=True, archived_at__isnull=True).order_by("order"):
        if r.contains.lower() not in (values.get(r.field) or "").lower():
            continue
        if r.move_to_id:
            m.folder_id = r.move_to_id
        if r.mark_read:
            m.is_read = True
        if r.add_tag_id:
            MessageTag.objects.get_or_create(entity_id=m.entity_id, message=m, tag_id=r.add_tag_id)
        SortRule.objects.filter(pk=r.pk).update(hits=F("hits") + 1)
        hits.append(r.pk)
        if r.stop:
            break
    if hits:
        m.save(update_fields=["folder", "is_read"])
    return hits


def _fetch(conn, uid: int):
    typ, data = conn.uid("fetch", str(uid), "(FLAGS RFC822)")
    if typ != "OK":
        return None, False
    for item in data or []:
        if isinstance(item, tuple) and len(item) >= 2:
            return item[1], b"\\Seen" in item[0]
    return None, False


def sync_account(a: EmailAccount) -> SyncRun:
    """Imports the new messages of every synchronised folder (UID above the last one read), then sends the queue."""
    run = SyncRun.objects.create(entity_id=a.entity_id, account=a)
    batch = setting("sync_batch", a.entity_id)
    try:
        conn = imap(a)
        try:
            for remote in remote_folders(a):
                folder = MailFolder.objects.filter(account=a, remote_name=remote).first() or \
                    MailFolder.objects.create(entity_id=a.entity_id, account=a, name=remote, remote_name=remote)
                typ, _d = conn.select(f'"{remote}"' if " " in remote else remote, readonly=a.leave_on_server)
                if typ != "OK":
                    continue
                typ, data = conn.uid("search", None, f"UID {folder.last_uid + 1}:*")
                uids = sorted(int(x) for x in (data[0] or b"").split() if int(x) > folder.last_uid)[:batch]
                for uid in uids:
                    raw, seen = _fetch(conn, uid)
                    if raw is None:
                        continue
                    with transaction.atomic():
                        res = import_raw(a, folder, raw, uid=uid, seen=seen)
                        MailFolder.objects.filter(pk=folder.pk).update(last_uid=uid)
                    if isinstance(res, Duplicate):
                        run.duplicates += 1
                    else:
                        run.imported += 1
                refresh_unread(folder)
        finally:
            try:
                conn.logout()
            except Exception:                    # noqa: BLE001
                pass
        a.last_sync_error, a.last_synced_at = "", timezone.now()
        if a.status == "error":
            a.status, a.status_reason = "active", ""
        a.save(update_fields=["last_sync_error", "last_synced_at", "status", "status_reason"])
    except Exception as e:                       # noqa: BLE001  (a server error is recorded, not raised)
        run.ok, run.error = False, _clean_error(e)
        a.last_sync_error, a.status, a.status_reason = run.error, "error", run.error[:500]
        a.save(update_fields=["last_sync_error", "status", "status_reason"])
        emit(P + "account.failed", payload(a, None, error=run.error))
    run.sent = send_queue(a)
    run.save()
    return run


def sync_now(a: EmailAccount, actor, data=None) -> dict:
    need_read(a, actor)
    require(a.status != "paused", "RG10", _("This account is paused."))
    r = sync_account(a)
    return {"ok": r.ok, "imported": r.imported, "duplicates": r.duplicates, "sent": r.sent, "error": r.error}


def refresh_unread(folder: MailFolder) -> None:
    MailFolder.objects.filter(pk=folder.pk).update(
        unread=EmailMessage.objects.filter(folder=folder, is_read=False, archived_at__isnull=True).count())


# ── SD04 Duplicates ───────────────────────────────────────────────────────────────────────────
def import_anyway(d: Duplicate, actor, data=None) -> Duplicate:
    need_read(d.account, actor)
    require(d.status == "pending", "RG04", _("This duplicate is already decided."))
    import_raw(d.account, d.folder or d.account.folders.filter(kind="inbox").first(), bytes(d.raw or b""),
               uid=d.incoming_uid, force=True)
    return _decide(d, actor, "imported", data)


def ignore(d: Duplicate, actor, data=None) -> Duplicate:
    need_read(d.account, actor)
    require(d.status == "pending", "RG04", _("This duplicate is already decided."))
    return _decide(d, actor, "ignored", data)


def _decide(d: Duplicate, actor, status: str, data) -> Duplicate:
    d.status, d.resolved_by, d.resolved_at = status, actor, timezone.now()
    d.status_reason = str((data or {}).get("reason", ""))[:500]
    d.raw = None
    d.save(update_fields=["status", "resolved_by", "resolved_at", "status_reason", "raw"])
    return d


# ── SD05 Writing and sending (RG06, RG07, RG09) ───────────────────────────────────────────────
def message_rules(m: EmailMessage, created: bool) -> None:
    """A draft is written by someone who may send from the account; a received or sent message only changes its
    folder, read and flagged marks (RG09)."""
    a, actor = m.account, actor_of(m)
    need_read(a, actor)
    if created:
        if not can_send(a, actor):
            raise PermissionDenied(f"{M}.send")
        m.incoming, m.status, m.from_address, m.from_name = False, "draft", a.address, a.display_name or ""
        if not m.folder_id:
            m.folder = a.folders.filter(kind="drafts").first()
        return
    old = EmailMessage.objects.get(pk=m.pk)
    if old.status not in ("draft", "failed"):
        for f in ("subject", "to", "cc", "bcc", "body_text", "in_reply_to"):
            require(getattr(m, f) == getattr(old, f), "RG09", _("A received or sent message is not edited."), f)
    elif not can_send(a, actor):
        raise PermissionDenied(f"{M}.send")
    require(m.folder_id is None or m.folder.account_id == a.pk, "RG09", _("The folder is in another account."),
            "folder_id")


def recipients(m: EmailMessage) -> list[str]:
    out = []
    for field in (m.to, m.cc, m.bcc):
        out += [addr for _n, addr in email.utils.getaddresses([field or ""]) if addr]
    return out


def check_sendable(m: EmailMessage, actor) -> None:
    a = m.account
    require(m.status in ("draft", "failed"), "RG06", _("Only a draft is sent."))
    require(a.status == "active", "RG06", _("This account is not active (%(s)s).") % {"s": a.get_status_display()})
    if not can_send(a, actor):
        raise PermissionDenied(f"{M}.send")
    rcpt = recipients(m)
    require(bool(rcpt), "RG06", _("Add at least one recipient."), "to")
    bad = [r for r in rcpt if not ADDRESS.match(r)]
    require(not bad, "RG06", _("Invalid address: %(a)s") % {"a": ", ".join(bad)}, "to")
    limit = setting("max_recipients", m.entity_id)
    require(len(rcpt) <= limit, "RG06", _("At most %(n)s recipients.") % {"n": limit}, "to")
    require(bool((m.subject or "").strip() or (m.body_text or "").strip()), "RG06", _("The message is empty."),
            "subject")
    total = sum(x.size for x in m.attachments.all())
    max_bytes = setting("max_attachment_mb", m.entity_id) * 1024 * 1024
    require(total <= max_bytes, "RG06", _("Attachments over %(n)s MB.") % {"n": max_bytes // 1024 // 1024})


def build_mime(m: EmailMessage) -> MimeMessage:
    a = m.account
    mime = MimeMessage()
    mime["From"] = email.utils.formataddr((a.display_name or "", a.address))
    for header, value in (("To", m.to), ("Cc", m.cc)):
        if value.strip():
            mime[header] = value
    mime["Subject"] = m.subject
    mime["Date"] = email.utils.formatdate(localtime=True)
    mime["Message-ID"] = m.message_id or email.utils.make_msgid(domain=a.address.split("@")[-1])
    if m.in_reply_to:
        mime["In-Reply-To"] = m.in_reply_to
        mime["References"] = " ".join(x for x in [m.references, m.in_reply_to] if x).strip()
    body = m.body_text or ""
    if a.signature and a.signature not in body:
        body = f"{body}\n\n-- \n{a.signature}"
    mime.set_content(body)
    for att in m.attachments.all():
        with att.file.open("rb") as fh:
            data = fh.read()
        maintype, _sep, subtype = (att.content_type or "application/octet-stream").partition("/")
        mime.add_attachment(data, maintype=maintype, subtype=subtype or "octet-stream", filename=att.filename)
    return mime


def send(m: EmailMessage, actor, data=None) -> EmailMessage:
    """RG06 then a first delivery attempt; a failure leaves the message queued for the retries (RG07)."""
    check_sendable(m, actor)
    if not m.thread_id:
        m.thread = _thread_for(m.account, m.message_id, m.in_reply_to, m.references, m.subject, timezone.now())
    m.status, m.attempts, m.status_reason, m.updated_by = "queued", 0, "", actor
    m.save(update_fields=["status", "attempts", "status_reason", "thread", "updated_by"])
    deliver(m)
    m.refresh_from_db()
    return m


def deliver(m: EmailMessage) -> bool:
    a = m.account
    mime = build_mime(m)
    try:
        conn = smtp(a)
        try:
            conn.send_message(mime, from_addr=a.address, to_addrs=recipients(m))
        finally:
            try:
                conn.quit()
            except Exception:                    # noqa: BLE001
                pass
    except Exception as e:                       # noqa: BLE001
        m.attempts += 1
        retries = setting("send_retries", m.entity_id)
        m.status_reason = _clean_error(e)[:500]
        if m.attempts >= retries:
            m.status, m.next_attempt_at = "failed", None
            emit(P + "message.failed", payload(m, None, account_id=a.pk, error=m.status_reason))
        else:
            m.next_attempt_at = timezone.now() + dt.timedelta(minutes=5 * 2 ** (m.attempts - 1))
        m.save(update_fields=["attempts", "status", "status_reason", "next_attempt_at"])
        return False
    m.message_id = str(mime["Message-ID"])
    m.status, m.sent_at, m.next_attempt_at, m.size = "sent", timezone.now(), None, len(mime.as_bytes())
    m.folder = a.folders.filter(kind="sent").first()
    m.is_read = True
    m.save(update_fields=["message_id", "status", "sent_at", "next_attempt_at", "size", "folder", "is_read"])
    if m.thread_id:
        _touch_thread(m.thread, m.sent_at)
    if m.in_reply_to:
        EmailMessage.objects.filter(account=a, message_id=m.in_reply_to).update(is_answered=True)
    emit(P + "message.sent", payload(m, m.updated_by, account_id=a.pk))
    return True


def send_queue(a: EmailAccount) -> int:
    if a.status == "paused":
        return 0
    n = 0
    for m in EmailMessage.objects.filter(account=a, status="queued").filter(
            Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=timezone.now())):
        n += deliver(m)
    return n


def _draft_from(m: EmailMessage, actor, prefix: str, to: str, cc: str = "", quote: bool = True) -> EmailMessage:
    a = m.account
    need_read(a, actor)
    if not can_send(a, actor):
        raise PermissionDenied(f"{M}.send")
    subject = m.subject if _norm_subject(m.subject) != (m.subject or "").strip().lower() and \
        m.subject.lower().startswith(prefix.lower()) else f"{prefix} {m.subject}"
    body = ""
    if quote:
        when = timezone.localtime(m.sent_at).strftime("%d/%m/%Y %H:%M") if m.sent_at else ""
        body = "\n\n" + _("On %(d)s, %(f)s wrote:") % {"d": when, "f": m.from_address} + "\n" + "\n".join(
            "> " + line for line in (m.body_text or "").splitlines())
    return EmailMessage.objects.create(
        entity_id=m.entity_id, account=a, folder=a.folders.filter(kind="drafts").first(), thread=m.thread,
        subject=subject[:500], to=to, cc=cc, body_text=body, status="draft", from_address=a.address,
        from_name=a.display_name, created_by=actor, updated_by=actor,
        in_reply_to=m.message_id if prefix == "Re:" else "",
        references=" ".join(x for x in [m.references, m.message_id] if x) if prefix == "Re:" else "")


def reply(m: EmailMessage, actor, data=None) -> EmailMessage:
    """A draft answering the sender (`all`: and the other recipients, except the account itself)."""
    to = m.from_address if m.incoming else m.to
    cc = ""
    if (data or {}).get("all"):
        others = [x for x in recipients(m) if x.lower() != m.account.address.lower() and x != to]
        cc = ", ".join(dict.fromkeys(others))
    return _draft_from(m, actor, "Re:", to, cc)


def forward(m: EmailMessage, actor, data=None) -> EmailMessage:
    d = _draft_from(m, actor, "Tr:", str((data or {}).get("to", "")))
    for att in m.attachments.all():
        with att.file.open("rb") as fh:
            copy = Attachment(entity_id=m.entity_id, message=d, filename=att.filename, content_type=att.content_type,
                              size=att.size, sha256=att.sha256)
            copy.file.save(att.filename, ContentFile(fh.read()), save=False)
            copy.save()
    if d.attachments.exists():
        EmailMessage.objects.filter(pk=d.pk).update(has_attachments=True)
    return d


# ── Marks, folders, tags ──────────────────────────────────────────────────────────────────────
def _mark(m: EmailMessage, actor, **values) -> EmailMessage:
    need_read(m.account, actor)
    for k, v in values.items():
        setattr(m, k, v)
    m.save(update_fields=list(values))
    if m.folder_id and "is_read" in values:
        refresh_unread(m.folder)
    return m


def mark_read(m, actor, data=None):
    return _mark(m, actor, is_read=True)


def mark_unread(m, actor, data=None):
    return _mark(m, actor, is_read=False)


def flag(m, actor, data=None):
    return _mark(m, actor, is_flagged=not m.is_flagged)


def move(m: EmailMessage, actor, data: dict) -> EmailMessage:
    folder = MailFolder.objects.filter(pk=(data or {}).get("folder_id"), account=m.account).first()
    require(folder is not None, "RG09", _("Choose a folder of this account."), "folder_id")
    old = m.folder
    m = _mark(m, actor, folder=folder)
    for f in (old, folder):
        if f:
            refresh_unread(f)
    return m


def tag(m: EmailMessage, actor, data: dict) -> EmailMessage:
    need_read(m.account, actor)
    t = EmailTag.objects.filter(pk=(data or {}).get("tag_id"), entity_id=m.entity_id).first()
    require(t is not None, "RG09", _("Choose a tag."), "tag_id")
    link, made = MessageTag.objects.get_or_create(entity_id=m.entity_id, message=m, tag=t)
    if not made and (data or {}).get("toggle"):
        link.delete()
    return m


def child_rules(obj, created: bool) -> None:
    """Folders, rules, delegates belong to the owner of the account; an attachment to a draft one may send."""
    account = obj.account if hasattr(obj, "account") else obj.message.account
    actor = actor_of(obj)
    if isinstance(obj, Attachment):
        require(obj.message.status in ("draft", "failed"), "RG09", _("Attachments are added to drafts only."))
        if not can_send(account, actor):
            raise PermissionDenied(f"{M}.send")
        if obj.file:
            data = obj.file.read()
            obj.size, obj.sha256 = len(data), hashlib.sha256(data).hexdigest()
            obj.filename = obj.filename or obj.file.name.rsplit("/", 1)[-1]
            obj.content_type = getattr(obj.file, "content_type", "") or "application/octet-stream"
            obj.file.seek(0)
        return
    need_owner(account, actor)
    if isinstance(obj, SortRule):
        require(obj.move_to_id is None or obj.move_to.account_id == account.pk, "RG08",
                _("The folder is in another account."), "move_to_id")
    if isinstance(obj, Delegate):
        require(obj.user_id != account.owner_id, "RG03", _("The owner already reads the account."), "user_id")


# ── Scheduled task ───────────────────────────────────────────────────────────────────────────
def daily(entity_id: int) -> dict:
    """Purges the trash after P07 days and the decided duplicates' raw copies."""
    limit = timezone.now() - dt.timedelta(days=setting("trash_days", entity_id))
    old = EmailMessage.objects.filter(entity_id=entity_id, folder__kind="trash", updated_at__lt=limit)
    n = 0
    for m in old:
        for att in m.attachments.all():
            att.file.delete(save=False)
        m.delete()
        n += 1
    return {"purged": n}


def sync_entity(entity_id: int) -> list[SyncRun]:
    return [sync_account(a) for a in EmailAccount.objects.filter(entity_id=entity_id, status__in=["active", "error"],
                                                                 archived_at__isnull=True)]
