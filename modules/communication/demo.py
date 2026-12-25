"""Demo of module 73 (called by seed_commercial_demo): an inbox with WhatsApp, email and web chat conversations
(one late, one resolved with a satisfaction score), press contacts, a published press release and its coverage,
two internal announcements, brand assets and a communication plan with its actions."""

from __future__ import annotations

import datetime as dt

from django.test.utils import override_settings
from django.utils import timezone


def seed(entity, user) -> bool:
    from modules.contacts.models import Contact

    from . import defaults
    from . import services as s
    from .models import (Announcement, BrandAsset, CommunicationPlan, Conversation, InboxChannel, MediaContact,
                         MediaCoverage, PlanAction, PressRelease)
    from .workflows import announcement_flow, conversation_flow, plan_flow, press_flow

    if Conversation.objects.filter(entity=entity).exists():
        return False
    defaults.install(entity)
    ch = {c.code: c for c in InboxChannel.objects.filter(entity=entity)}
    for c in ch.values():
        if c.default_assignee_id is None:
            c.default_assignee = user
            c.save(update_fields=["default_assignee", "updated_at"])
    now = timezone.now()

    with override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
        # F01–F04 — inbox
        m = s.receive(channel=ch["whatsapp"], address="+237 699 11 22 33", name="Awa Ndiaye",
                      body="Bonjour, le devis pour les 20 postes est-il prêt ?")
        s.reply(m.conversation, user, {"canned": "bonjour"})
        s.receive(channel=ch["whatsapp"], address="+237 699 11 22 33", name="Awa Ndiaye",
                  body="Merci. Pouvez-vous l'envoyer avant vendredi ?")
        s.add_note(m.conversation, user, {"text": "Devis D-2026-0042 en cours de validation par la direction."})

        late = s.receive(channel=ch["email"], address="achats@sahel-demo.cm", name="Ibrahim Moussa",
                         subject="Réclamation livraison", body="La livraison de lundi est incomplète : 3 cartons manquent.")
        Conversation.objects.filter(pk=late.conversation_id).update(
            response_due_at=now - dt.timedelta(hours=3), is_overdue=True, priority=2)

        done = s.receive(channel=ch["webchat"], address="visiteur-4821", name="Clarisse Ebogo",
                         body="Quels sont vos horaires d'ouverture le samedi ?")
        s.reply(done.conversation, user, {"canned": "horaires"})
        conversation_flow.run(Conversation.objects.get(pk=done.conversation_id), "resolve", actor=user,
                              data={"satisfaction": 5})

        s.receive(channel=ch["facebook"], address="fb:100045", name="Thierry Ngando",
                  body="Vous livrez à Kribi ?")

        # F08–F10 — press relations
        journalists = [("Martine Essomba", "m.essomba@quotidien-demo.cm", "Le Quotidien économique", "press"),
                       ("Paul Atangana", "p.atangana@radio-demo.cm", "Radio Centre", "radio"),
                       ("Sandrine Mvondo", "redaction@eco-online-demo.cm", "Éco en ligne", "online")]
        for name, email, outlet, kind in journalists:
            c = Contact.objects.filter(entity=entity, email=email).first()
            if c is None:
                c = Contact(entity=entity, kind="person", name=name, email=email, created_by=user)
                c.refresh_search_keys()
                c.save()
            MediaContact.objects.get_or_create(entity=entity, contact=c, defaults={
                "outlet": outlet, "media_type": kind, "beat": "économie, entreprises", "lists": "economie"})
        rel = PressRelease.objects.create(
            entity=entity, title="Ouverture de notre agence de Douala-Bonapriso",
            summary="Une nouvelle agence pour servir les entreprises du littoral.",
            body="Notre entreprise ouvre le 15 janvier une agence à Bonapriso, avec 12 collaborateurs.",
            press_list="economie", spokesperson=user)
        press_flow.run(rel, "submit", actor=user)
        press_flow.run(PressRelease.objects.get(pk=rel.pk), "approve", actor=user)
        press_flow.run(PressRelease.objects.get(pk=rel.pk), "publish", actor=user,
                       data={"link": "https://exemple-demo.cm/presse/agence-bonapriso"})
        for outlet, title, tone, reach in [("Le Quotidien économique", "Une agence de plus à Bonapriso", "positive", 25000),
                                           ("Radio Centre", "Journal de 7 h : nouvelle agence", "neutral", 80000)]:
            MediaCoverage.objects.create(entity=entity, release=rel, outlet=outlet, title=title, tone=tone,
                                         reach=reach, published_on=timezone.localdate())
        draft = PressRelease.objects.create(entity=entity, title="Bilan annuel 2026",
                                            body="Chiffres clés de l'année.", press_list="economie",
                                            embargo_until=now + dt.timedelta(days=20))
        assert draft.pk

    # F11 — internal announcements
    a1 = Announcement.objects.create(entity=entity, title="Fermeture des bureaux le 31 décembre",
                                     body="Les bureaux ferment à 13 h le 31 décembre. Bonnes fêtes à toutes et à tous.",
                                     pinned=True, requires_ack=True)
    announcement_flow.run(a1, "publish", actor=user)
    a2 = Announcement.objects.create(entity=entity, title="Nouvelle charte graphique",
                                     body="La charte 2027 est disponible dans les éléments de marque.")
    announcement_flow.run(a2, "publish", actor=user)

    # F12 — brand assets
    for code, name, kind, value in [("logo-principal", "Logo principal", "logo", ""),
                                    ("bleu-marque", "Bleu de la marque", "color", "#0B5FFF"),
                                    ("police-titres", "Police des titres", "font", "Inter Bold"),
                                    ("charte-2027", "Charte graphique 2027", "guideline", "")]:
        BrandAsset.objects.get_or_create(entity=entity, code=code, defaults={
            "name": name, "kind": kind, "value": value,
            "file_url": "" if value else f"https://exemple-demo.cm/marque/{code}.pdf"})

    # F13 — communication plan
    plan = CommunicationPlan.objects.create(
        entity=entity, name="Plan de communication 2027", year=2027,
        objective="Faire connaître l'agence de Bonapriso et doubler les demandes entrantes.",
        audiences="PME du littoral, partenaires, presse économique",
        key_messages="Proximité, réactivité, conseil", owner=user)
    plan_flow.run(plan, "activate", actor=user)
    today = timezone.localdate()
    for title, channel, due, state, target, actual in [
            ("Communiqué d'ouverture", "Presse", -10, "done", "3 retombées", "2 retombées"),
            ("Campagne newsletter de janvier", "Courriel", 20, "doing", "30 % d'ouverture", ""),
            ("Journée portes ouvertes", "Événement", 45, "todo", "150 visiteurs", "")]:
        PlanAction.objects.create(entity=entity, plan=plan, title=title, channel=channel, owner=user,
                                  due_on=today + dt.timedelta(days=due), state=state,
                                  target_value=target, actual_value=actual, indicator=target.split(" ", 1)[-1])
    return True
