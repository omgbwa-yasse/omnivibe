"""Add-on 138 → 116: a received e-mail becomes incoming mail (MR1–MR4)."""
from email.message import EmailMessage as Mime

import pytest
from django.core.exceptions import ValidationError

from addons.webmail_mail_registry import services as r
from addons.webmail_mail_registry.models import RegisteredEmail
from modules.contacts import permissions as CP
from modules.contacts.models import Contact
from modules.correspondence import permissions as KP
from modules.correspondence.models import Mail
from modules.webmail import services as s
from modules.webmail.models import EmailAccount, EmailMessage, MailFolder
from omni.core.permissions import PermissionDenied
from omni.core.settings import set_setting
from omni.testing import PositionFactory, UserFactory, holder
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db


def raw(msg_id="<m1@ext.org>", frm="Jean Mbarga <jean@ext.org>"):
    m = Mime()
    m["From"], m["To"], m["Subject"], m["Message-ID"] = frm, "courrier@mairie.cm", "Demande de permis", msg_id
    m["Date"] = "Wed, 23 Dec 2026 10:00:00 +0000"
    m.set_content("Je sollicite un permis de bâtir.")
    m.add_attachment(b"%PDF", maintype="application", subtype="pdf", filename="plan.pdf")
    return m.as_bytes()


@pytest.fixture
def w(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    w = world("webmail")
    perms = [p for p in module_perms("webmail") if not p.endswith(("view_all", "manage_account"))]
    w.clerk = holder(PositionFactory(unit=w.unit, title="Courrier"), *perms, KP.VIEW, KP.ADD, CP.ADD, CP.VIEW)
    w.bob = holder(PositionFactory(unit=w.unit, title="Bob"), *perms, KP.VIEW, KP.ADD, CP.ADD)
    acc = EmailAccount(entity=w.a, name="Courrier", address="courrier@mairie.cm", imap_host="imap.mairie.cm",
                       smtp_host="smtp.mairie.cm", username="courrier", shared=True, created_by=w.clerk,
                       updated_by=w.clerk)
    s.account_rules(acc, True)
    acc.save()
    w.acc = acc
    w.inbox = MailFolder.objects.get(account=acc, kind="inbox")
    return w


def test_register_received_email(w):
    m = s.import_raw(w.acc, w.inbox, raw())
    link = r.register(message=m, actor=w.clerk)
    mail = Mail.objects.get(pk=link.mail_id)
    assert mail.direction == Mail.Direction.INCOMING and mail.channel == "email" and mail.subject == "Demande de permis"
    assert mail.their_reference == "<m1@ext.org>" and "plan.pdf" in mail.summary
    assert mail.correspondent.email == "jean@ext.org" and mail.correspondent.name == "Jean Mbarga"
    assert link.mail_number == mail.number
    with pytest.raises(ValidationError):                                    # MR1 once
        r.register(message=m, actor=w.clerk)
    m2 = s.import_raw(w.acc, w.inbox, raw("<m2@ext.org>"))
    r.register(message=m2, actor=w.clerk)
    assert Contact.objects.filter(entity=w.a, email="jean@ext.org").count() == 1   # contact reused


def test_rules(w):
    m = s.import_raw(w.acc, w.inbox, raw())
    with pytest.raises(PermissionDenied):                                   # MR2: not a reader of the mailbox
        r.register(message=m, actor=w.bob)
    d = EmailMessage.objects.create(entity=w.a, account=w.acc, subject="Brouillon", status="draft")
    with pytest.raises(ValidationError):                                    # MR1: only received
        r.register(message=d, actor=w.clerk)


def test_auto_for_shared_mailbox_and_api(w, django_capture_on_commit_callbacks):
    set_setting("webmail", "registry.auto_shared", True, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    with django_capture_on_commit_callbacks(execute=True):
        m = s.import_raw(w.acc, w.inbox, raw())
    assert RegisteredEmail.objects.filter(message=m).exists()
    m2 = s.import_raw(w.acc, w.inbox, raw("<m3@ext.org>"))
    res = client(w.clerk).post(f"/api/v1/webmail_mail_registry/{m2.pk}/register", {}, format="json")
    assert res.status_code == 201 and res.json()["number"]
