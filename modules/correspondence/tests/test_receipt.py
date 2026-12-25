"""Acknowledgement of receipt through the document engine (module 121)."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from modules.contacts.models import Contact
from modules.correspondence import permissions as P
from modules.correspondence.services import mail as svc
from modules.documents.services import ADMIN, save_letterhead, save_template
from omni.testing import EntityFactory, PositionFactory, UnitFactory, holder


@pytest.fixture
def setup(db):
    entity = EntityFactory(name="Mairie")
    unit = UnitFactory(entity=entity)
    clerk = holder(PositionFactory(unit=unit), P.VIEW, P.ADD)
    boss = holder(PositionFactory(unit=unit), P.VIEW, P.VIEW_CONFIDENTIAL, ADMIN)
    who = Contact.objects.create(entity=entity, kind=Contact.Kind.PERSON, name="Marie Ngo Bassa")
    mail = svc.register_mail(actor=clerk, entity_id=entity.pk, direction="in", correspondent_id=who.pk,
                             subject="Demande d'acte de naissance", their_reference="REF-118")
    secret = svc.register_mail(actor=clerk, entity_id=entity.pk, direction="in", correspondent_id=who.pk,
                               subject="Litige foncier", confidential=True)
    out = svc.register_mail(actor=clerk, entity_id=entity.pk, direction="out", correspondent_id=who.pk,
                            subject="Réponse")
    return type("S", (), dict(entity=entity, clerk=clerk, boss=boss, mail=mail, secret=secret, out=out))


def get(user, mail):
    c = APIClient()
    c.force_authenticate(user)
    return c.get(f"/api/v1/correspondence/mails/{mail.pk}/receipt")


def test_receipt_pdf_uses_template_letterhead_and_masks_confidential(setup):
    save_letterhead(actor=setup.boss, entity_id=setup.entity.pk, title="Commune de Douala 1er", lines="",
                    footer="Mentions légales")
    r = get(setup.clerk, setup.mail)
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    assert f"AR-{setup.mail.number}.pdf" in r["Content-Disposition"]
    for text in (setup.mail.number, "Marie Ngo Bassa", "REF-118", "Commune de Douala 1er", "Mentions légales"):
        assert text.encode("cp1252") in r.content, text
    assert b"Litige foncier" not in get(setup.clerk, setup.secret).content
    assert b"Litige foncier" in get(setup.boss, setup.secret).content


def test_receipt_follows_the_entity_template_and_refuses_outgoing(setup):
    save_template(actor=setup.boss, entity_id=setup.entity.pk, code="correspondence_receipt", subject="AR",
                  body="Reçu : {{ mail.number }}")
    assert f"Reçu : {setup.mail.number}".encode("cp1252") in get(setup.clerk, setup.mail).content
    assert get(setup.clerk, setup.out).status_code == 422
