"""Add-on helpdesk_email_whatsapp: RG01–RG04."""
import pytest

from addons.helpdesk_email_whatsapp.models import TicketLink
from modules.communication import services as comm
from modules.communication.models import InboxChannel, Message
from modules.helpdesk import permissions as HP
from modules.helpdesk.services import tickets as hd
from omni.testing import PositionFactory, holder
from omni.vertical_testing import client, module_perms, world

pytestmark = pytest.mark.django_db


@pytest.fixture
def w(db, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    w = world("communication", "crm", "helpdesk")
    w.tech = holder(PositionFactory(unit=w.unit, title="Technicien"), *HP.ALL, *module_perms("communication"))
    w.mailbox = InboxChannel.objects.get(entity=w.a, code="email")
    w.wa = InboxChannel.objects.get(entity=w.a, code="whatsapp")
    w.sms = InboxChannel.objects.filter(entity=w.a, kind="sms").first()
    return w


def inbound(w, channel, body, address="+237699001122", **kw):
    return comm.receive(channel=channel, address=address, body=body, name="M. Biyong", **kw)


def test_rg01_rg02_message_opens_ticket_then_comments(w, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        m1 = inbound(w, w.wa, "Mon imprimante ne marche plus depuis ce matin")
    link = TicketLink.objects.get(conversation=m1.conversation)
    t = link.ticket
    assert t.title.startswith("Mon imprimante") and "M. Biyong" in t.description and "WhatsApp" in t.description
    with django_capture_on_commit_callbacks(execute=True):
        inbound(w, w.wa, "Elle affiche erreur 52")
    assert t.comments.filter(body="Elle affiche erreur 52", internal=False).count() == 1
    assert TicketLink.objects.count() == 1


def test_rg03_rg04_agent_answer_and_resolution_go_back(w, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        m1 = inbound(w, w.mailbox, "Accès VPN impossible", address="client@exemple.cm", subject="VPN")
    t = TicketLink.objects.get(conversation=m1.conversation).ticket
    assert t.title == "VPN"
    with django_capture_on_commit_callbacks(execute=True):
        hd.add_comment(actor=w.tech, ticket=t, body="Pouvez-vous redémarrer le poste ?")
        hd.add_comment(actor=w.tech, ticket=t, body="note interne", internal=True)
    out = Message.objects.filter(conversation=m1.conversation, direction="out")
    assert list(out.values_list("body", flat=True)) == ["Pouvez-vous redémarrer le poste ?"]
    t.refresh_from_db()
    with django_capture_on_commit_callbacks(execute=True):
        hd.start_ticket(actor=w.tech, ticket=t)
        hd.resolve_ticket(actor=w.tech, ticket=t, resolution="Certificat renouvelé")
    assert out.filter(body__contains="Certificat renouvelé").exists()
    assert t.comments.count() == 2                               # nothing echoed back into the ticket


def test_channel_not_listed_and_api(w, django_capture_on_commit_callbacks):
    if w.sms is not None:
        with django_capture_on_commit_callbacks(execute=True):
            inbound(w, w.sms, "Juste une question")
        assert not TicketLink.objects.exists()
    with django_capture_on_commit_callbacks(execute=True):
        inbound(w, w.wa, "Écran noir")
    data = client(w.tech).get(f"/api/v1/helpdesk_email_whatsapp/links?entity={w.a.pk}").json()
    assert data["items"][0]["channel"] == "whatsapp"
