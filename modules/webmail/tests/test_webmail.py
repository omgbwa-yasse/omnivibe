"""Module 138 Webmail: one test per rule (RG01–RG12) against an in-memory IMAP/SMTP server."""
import datetime as dt
from email.message import EmailMessage as Mime

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from modules.webmail import services as s
from modules.webmail.models import (
    Attachment,
    Delegate,
    Duplicate,
    EmailAccount,
    EmailMessage,
    EmailTag,
    MailFolder,
    MessageTag,
    SortRule,
    Thread,
)
from modules.webmail.workflows import account_flow
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical import BusinessRuleError
from omni.vertical_testing import (
    assert_contract,
    assert_defaults_idempotent,
    assert_isolated,
    client,
    module_perms,
    world,
)

M = "webmail"
pytestmark = pytest.mark.django_db


class FakeServer:
    """In-memory mailbox: folders of (uid, raw, flags); records what SMTP sends."""

    def __init__(self):
        self.folders = {"INBOX": []}
        self.sent = []
        self.fail_imap = self.fail_smtp = None
        self.logins = []

    def deliver(self, raw: bytes, folder="INBOX", seen=False):
        box = self.folders.setdefault(folder, [])
        box.append((len(box) + 1, raw, b"\\Seen" if seen else b""))


class FakeImap:
    def __init__(self, server, account):
        if server.fail_imap:
            raise server.fail_imap
        self.server, self.current = server, None
        server.logins.append(("imap", account.username, s.password(account)))

    def select(self, name, readonly=False):
        self.current = name.strip('"')
        return ("OK", [str(len(self.server.folders.get(self.current, []))).encode()]) \
            if self.current in self.server.folders else ("NO", [b"no folder"])

    def uid(self, command, *args):
        box = self.server.folders[self.current]
        if command == "search":
            start = int(args[1].split()[1].split(":")[0])
            return "OK", [b" ".join(str(u).encode() for u, _r, _f in box if u >= start)]
        if command == "fetch":
            for u, raw, flags in box:
                if u == int(args[0]):
                    return "OK", [(f"1 (UID {u} FLAGS ({flags.decode()}) RFC822 {{{len(raw)}}}".encode(), raw), b")"]
            return "OK", [None]
        raise AssertionError(command)

    def logout(self):
        return "BYE", []


class FakeSmtp:
    def __init__(self, server, account):
        self.server = server
        server.logins.append(("smtp", account.username, s.password(account)))

    def send_message(self, mime, from_addr=None, to_addrs=None):
        if self.server.fail_smtp:
            raise self.server.fail_smtp
        self.server.sent.append((from_addr, list(to_addrs), mime))

    def quit(self):
        pass


@pytest.fixture
def server(monkeypatch):
    srv = FakeServer()
    monkeypatch.setattr(s, "IMAP_FACTORY", lambda a: FakeImap(srv, a))
    monkeypatch.setattr(s, "SMTP_FACTORY", lambda a: FakeSmtp(srv, a))
    return srv


@pytest.fixture
def w(settings, tmp_path, server):
    settings.MEDIA_ROOT = tmp_path
    w = world(M)
    perms = [p for p in module_perms(M) if not p.endswith(("view_all", "manage_account"))]
    w.alice = holder(PositionFactory(unit=w.unit, title="Alice"), *perms)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *perms)
    w.srv = server
    return w


def setp(w, key, value):
    set_setting(M, key, value, actor=UserFactory(is_superuser=True), target_id=w.a.pk)


def put(obj, actor, rules=None, validate=None):
    created = obj.pk is None
    if created:
        obj.created_by = actor
    obj.updated_by = actor
    if validate:
        validate(obj)
    if rules:
        rules(obj, created)
    obj.save()
    return obj


def account(w, by=None, **kw):
    data = {"name": "Accueil", "address": "accueil@exemple.org", "imap_host": "imap.exemple.org",
            "smtp_host": "smtp.exemple.org", "username": "accueil", **kw}
    a = put(EmailAccount(entity=w.a, **data), by or w.alice, s.account_rules, s.validate_account)
    s.set_password(a, by or w.alice, {"password": "s3cret!"})
    return a


def mail(subject="Bonjour", frm="Jean <jean@ext.org>", to="accueil@exemple.org", msg_id="<m1@ext.org>",
         body="Corps du message", reply_to=None, attach=None, html=None):
    m = Mime()
    m["From"], m["To"], m["Subject"] = frm, to, subject
    m["Date"] = "Wed, 23 Dec 2026 10:00:00 +0000"
    if msg_id:
        m["Message-ID"] = msg_id
    if reply_to:
        m["In-Reply-To"] = reply_to
    m.set_content(body)
    if html:
        m.add_alternative(html, subtype="html")
    if attach:
        m.add_attachment(attach[1], maintype="application", subtype="pdf", filename=attach[0])
    return m.as_bytes()


def draft(w, a, by=None, **kw):
    kw.setdefault("to", "client@ext.org")
    kw.setdefault("subject", "Devis")
    kw.setdefault("body_text", "Veuillez trouver…")
    return put(EmailMessage(entity=w.a, account=a, **kw), by or w.alice, s.message_rules)


# ── Contract, defaults, isolation ─────────────────────────────────────────────────────────────
def test_contract_defaults_isolation(w):
    assert_contract(M)
    assert_defaults_idempotent(M, w.a)
    a = account(w, by=w.manager)
    assert set(MailFolder.objects.filter(account=a).values_list("kind", flat=True)) >= {"inbox", "sent", "drafts",
                                                                                          "trash"}
    assert_isolated(w.api_b, "webmail/accounts", a.pk)


def test_rg01_account_configuration(w):
    with pytest.raises(BusinessRuleError):
        account(w, address="pas-une-adresse")
    with pytest.raises(BusinessRuleError):
        account(w, imap_port=70000)
    with pytest.raises(BusinessRuleError, match="RG01|nencrypted|chiffr"):
        account(w, smtp_security="none")
    setp(w, "allow_unencrypted", True)
    account(w, smtp_security="none", address="b@exemple.org")
    setp(w, "allowed_domains", "corp.org")
    with pytest.raises(BusinessRuleError):
        account(w, address="c@exemple.org")
    account(w, address="d@corp.org", imap_host="mail.corp.org", smtp_host="corp.org")


def test_rg02_password_encrypted_never_returned(w):
    a = account(w)
    a.refresh_from_db()
    assert a.secret and "s3cret" not in a.secret and s.password(a) == "s3cret!"
    body = client(w.alice).get(f"/api/v1/webmail/accounts/{a.pk}").json()
    assert "secret" not in body and "s3cret" not in str(body)
    r = client(w.alice).post(f"/api/v1/webmail/accounts/{a.pk}/set-password", {"password": "nouveau"}, format="json")
    assert r.status_code == 200 and "nouveau" not in r.content.decode()
    a.refresh_from_db()
    assert s.password(a) == "nouveau"
    with pytest.raises(PermissionDenied):
        s.set_password(a, w.bob, {"password": "pirate"})


def test_rg03_access_owner_delegate(w):
    a = account(w)
    w.srv.deliver(mail())
    s.sync_account(a)
    assert client(w.bob).get("/api/v1/webmail/messages").json()["total"] == 0
    assert client(w.bob).get("/api/v1/webmail/accounts").json()["total"] == 0
    put(Delegate(entity=w.a, account=a, user=w.bob), w.alice, s.child_rules)
    assert client(w.bob).get("/api/v1/webmail/messages").json()["total"] == 1
    with pytest.raises(PermissionDenied):
        draft(w, a, by=w.bob)
    Delegate.objects.filter(account=a, user=w.bob).update(can_send=True)
    draft(w, a, by=w.bob)
    with pytest.raises(PermissionDenied):
        put(Delegate(entity=w.a, account=a, user=w.manager), w.bob, s.child_rules)
    # manager has view_all
    assert w.api.get("/api/v1/webmail/accounts").json()["total"] == 1


# ── SD03 Import ───────────────────────────────────────────────────────────────────────────────
def test_sync_imports_new_messages_once(w):
    a = account(w)
    w.srv.deliver(mail(attach=("devis.pdf", b"%PDF-1.4 test")))
    w.srv.deliver(mail(subject="Deuxième", msg_id="<m2@ext.org>"), seen=True)
    r = s.sync_account(a)
    assert (r.ok, r.imported, r.duplicates) == (True, 2, 0)
    assert ("imap", "accueil", "s3cret!") in w.srv.logins
    m1 = EmailMessage.objects.get(account=a, message_id="<m1@ext.org>")
    assert m1.incoming and m1.from_address == "jean@ext.org" and m1.from_name == "Jean" and not m1.is_read
    assert m1.has_attachments and m1.attachments.get().filename == "devis.pdf"
    assert EmailMessage.objects.get(message_id="<m2@ext.org>").is_read
    inbox = MailFolder.objects.get(account=a, kind="inbox")
    assert inbox.last_uid == 2 and inbox.unread == 1
    assert s.sync_account(a).imported == 0
    a.refresh_from_db()
    assert a.last_synced_at is not None


def test_rg04_duplicates(w):
    a = account(w)
    w.srv.deliver(mail())
    w.srv.deliver(mail(subject="Bonjour (renvoi)"))
    r = s.sync_account(a)
    assert (r.imported, r.duplicates) == (1, 1)
    d = Duplicate.objects.get(account=a)
    assert d.status == "pending" and d.existing.message_id == "<m1@ext.org>"
    s.import_anyway(d, w.alice)
    assert EmailMessage.objects.filter(account=a).count() == 2
    with pytest.raises(BusinessRuleError):
        s.ignore(d, w.alice)
    # Without Message-ID, the fingerprint (from, subject, date) is used.
    w.srv.deliver(mail(msg_id=None, subject="Sans id"))
    w.srv.deliver(mail(msg_id=None, subject="Sans id"))
    assert s.sync_account(a).duplicates == 1
    assert Duplicate.objects.filter(reason="fingerprint").exists()


def test_rg05_threads(w):
    a = account(w)
    w.srv.deliver(mail(subject="Réunion", msg_id="<a@x>"))
    w.srv.deliver(mail(subject="Re: Réunion", msg_id="<b@x>", reply_to="<a@x>"))
    w.srv.deliver(mail(subject="RE: Réunion", msg_id="<c@x>"))
    w.srv.deliver(mail(subject="Autre sujet", msg_id="<d@x>"))
    s.sync_account(a)
    t = EmailMessage.objects.get(message_id="<a@x>").thread
    assert EmailMessage.objects.get(message_id="<b@x>").thread == t
    assert EmailMessage.objects.get(message_id="<c@x>").thread == t
    assert EmailMessage.objects.get(message_id="<d@x>").thread != t
    t.refresh_from_db()
    assert t.message_count == 3 and EmailMessage.objects.get(message_id="<a@x>").is_answered


def test_rg08_sorting_rules(w):
    a = account(w)
    news = MailFolder.objects.create(entity=w.a, account=a, name="Lettres")
    tag = EmailTag.objects.create(entity=w.a, code="news", name="Lettres")
    put(SortRule(entity=w.a, account=a, name="Newsletters", field="from", contains="lettre@", move_to=news,
                 add_tag=tag, mark_read=True), w.alice, s.child_rules)
    w.srv.deliver(mail(frm="lettre@media.org", msg_id="<n@x>"))
    w.srv.deliver(mail(msg_id="<o@x>"))
    s.sync_account(a)
    n = EmailMessage.objects.get(message_id="<n@x>")
    assert n.folder == news and n.is_read and MessageTag.objects.filter(message=n, tag=tag).exists()
    assert EmailMessage.objects.get(message_id="<o@x>").folder.kind == "inbox"
    other = account(w, address="autre@exemple.org", by=w.bob)
    with pytest.raises(BusinessRuleError):
        put(SortRule(entity=w.a, account=a, name="x", contains="y",
                     move_to=MailFolder.objects.get(account=other, kind="inbox")), w.alice, s.child_rules)


def test_rg11_html_sanitized(w):
    a = account(w)
    html = ('<p onclick="steal()">Salut</p><script>alert(1)</script><a href="javascript:evil()">x</a>'
            '<iframe src="http://x"></iframe><img src="cid:logo">')
    w.srv.deliver(mail(html=html))
    s.sync_account(a)
    h = EmailMessage.objects.get(account=a).body_html
    assert "Salut" in h and "script" not in h.lower() and "onclick" not in h and "javascript" not in h
    assert "iframe" not in h and 'src="cid:logo"' in h


def test_rg10_server_error_recorded_then_recovered(w):
    a = account(w)
    w.srv.fail_imap = OSError("connection refused")
    r = s.sync_account(a)
    a.refresh_from_db()
    assert not r.ok and a.status == "error" and "refused" in a.last_sync_error
    assert "s3cret" not in a.last_sync_error
    res = s.test_connection(a, w.alice)
    assert res["imap"].startswith("OSError") and res["smtp"] == "ok"
    w.srv.fail_imap = None
    assert s.sync_account(a).ok
    a.refresh_from_db()
    assert a.status == "active" and a.last_sync_error == ""


# ── SD05 Sending ──────────────────────────────────────────────────────────────────────────────
def test_rg06_send(w):
    a = account(w, signature="Service accueil")
    d = draft(w, a)
    assert d.status == "draft" and d.folder.kind == "drafts" and d.from_address == a.address
    m = s.send(d, w.alice)
    assert m.status == "sent" and m.folder.kind == "sent" and m.message_id.startswith("<")
    frm, to, mime = w.srv.sent[0]
    assert frm == a.address and to == ["client@ext.org"] and "Service accueil" in mime.get_content()
    with pytest.raises(BusinessRuleError):
        s.send(m, w.alice)
    for bad in ({"to": ""}, {"to": "pas une adresse"}, {"subject": "", "body_text": ""}):
        with pytest.raises(BusinessRuleError):
            s.send(draft(w, a, **bad), w.alice)
    setp(w, "max_recipients", 2)
    with pytest.raises(BusinessRuleError):
        s.send(draft(w, a, to="a@x.org, b@x.org", cc="c@x.org"), w.alice)


def test_rg07_retries_then_failed(w):
    setp(w, "send_retries", 2)
    a = account(w)
    w.srv.fail_smtp = OSError("smtp down")
    m = s.send(draft(w, a), w.alice)
    assert m.status == "queued" and m.attempts == 1 and m.next_attempt_at
    assert s.send_queue(a) == 0          # not yet due
    EmailMessage.objects.filter(pk=m.pk).update(next_attempt_at=timezone.now() - dt.timedelta(minutes=1))
    s.send_queue(a)
    m.refresh_from_db()
    assert m.status == "failed" and m.attempts == 2
    w.srv.fail_smtp = None
    m = s.send(m, w.alice)               # a failed message can be sent again
    assert m.status == "sent"


def test_rg09_received_and_sent_are_not_edited(w):
    a = account(w)
    w.srv.deliver(mail())
    s.sync_account(a)
    m = EmailMessage.objects.get(account=a)
    m.subject = "falsifié"
    with pytest.raises(BusinessRuleError, match="RG09|edited|modifi"):
        put(m, w.alice, s.message_rules)
    m.refresh_from_db()
    m.is_flagged = True
    put(m, w.alice, s.message_rules)
    arch = MailFolder.objects.get(account=a, kind="archive")
    s.move(m, w.alice, {"folder_id": arch.pk})
    m.refresh_from_db()
    assert m.folder == arch
    sent = s.send(draft(w, a), w.alice)
    with pytest.raises(BusinessRuleError):
        put(Attachment(entity=w.a, message=sent, file=SimpleUploadedFile("x.txt", b"x")), w.alice, s.child_rules)


def test_reply_and_forward(w):
    a = account(w)
    w.srv.deliver(mail(to="accueil@exemple.org, collegue@exemple.org", attach=("plan.pdf", b"%PDF")))
    s.sync_account(a)
    m = EmailMessage.objects.get(account=a)
    r = s.reply(m, w.alice, {"all": True})
    assert r.subject == "Re: Bonjour" and r.to == "jean@ext.org" and r.cc == "collegue@exemple.org"
    assert r.in_reply_to == "<m1@ext.org>" and r.thread == m.thread and "> Corps du message" in r.body_text
    sent = s.send(r, w.alice)
    _f, _t, mime = w.srv.sent[-1]
    assert mime["In-Reply-To"] == "<m1@ext.org>" and sent.status == "sent"
    m.refresh_from_db()
    assert m.is_answered
    f = s.forward(m, w.alice, {"to": "chef@exemple.org"})
    assert f.subject == "Tr: Bonjour" and f.attachments.get().filename == "plan.pdf"


def test_tags_marks_pause_and_daily(w):
    a = account(w)
    assert_defaults_idempotent(M, w.a)
    w.srv.deliver(mail())
    s.sync_account(a)
    m = EmailMessage.objects.get(account=a)
    t = EmailTag.objects.get(entity=w.a, code="important")
    s.tag(m, w.alice, {"tag_id": t.pk})
    assert MessageTag.objects.filter(message=m, tag=t).exists()
    s.mark_read(m, w.alice)
    assert MailFolder.objects.get(account=a, kind="inbox").unread == 0
    with pytest.raises(PermissionDenied):
        s.mark_unread(m, w.bob)
    account_flow.run(a, "pause", actor=w.alice, data={"reason": "Congés"})
    a.refresh_from_db()
    with pytest.raises(BusinessRuleError):
        s.sync_now(a, w.alice)
    with pytest.raises(BusinessRuleError):
        s.send(draft(w, a), w.alice)
    trash = MailFolder.objects.get(account=a, kind="trash")
    s.move(m, w.alice, {"folder_id": trash.pk})
    EmailMessage.objects.filter(pk=m.pk).update(updated_at=timezone.now() - dt.timedelta(days=40))
    assert s.daily(w.a.pk) == {"purged": 1}
    assert not Thread.objects.filter(messages__isnull=False).exists()


def test_api_flow(w):
    api = client(w.alice)
    r = api.post("/api/v1/webmail/accounts", {"entity_id": w.a.pk, "name": "Moi", "address": "moi@exemple.org",
                                              "imap_host": "imap.exemple.org", "smtp_host": "smtp.exemple.org",
                                              "username": "moi"}, format="json")
    assert r.status_code == 201, r.content
    acc = r.json()
    assert acc["number"].startswith("BAL-") and acc["owner_id"] == w.alice.pk
    api.post(f"/api/v1/webmail/accounts/{acc['id']}/set-password", {"password": "pw"}, format="json")
    w.srv.deliver(mail())
    res = api.post(f"/api/v1/webmail/accounts/{acc['id']}/sync-now", {}, format="json").json()["result"]
    assert res["imported"] == 1
    d = api.post("/api/v1/webmail/messages", {"entity_id": w.a.pk, "account_id": acc["id"], "to": "x@ext.org",
                                              "subject": "Test", "body_text": "ok"}, format="json")
    assert d.status_code == 201, d.content
    sent = api.post(f"/api/v1/webmail/messages/{d.json()['id']}/send", {}, format="json").json()
    assert sent["status"] == "sent"
    assert api.get("/api/v1/webmail/_dashboard", {"entity": w.a.pk}).status_code == 200


def test_every_emitted_event_is_declared():
    import pathlib
    import re

    from omni.events import bus
    src = (pathlib.Path(__file__).parents[1] / "services.py").read_text(encoding="utf-8")
    names = {f"webmail.{n}" for n in re.findall(r'emit\(P \+ "([a-z_.]+)"', src)}
    assert names and names <= set(bus.catalog), names - set(bus.catalog)
