"""Demo of module 24 (called by seed_commercial_demo): subscribers, a sent A/B newsletter with opens, clicks and
a lead, a campaign to approve, a scheduled SMS-free campaign, costs and a month of content calendar."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal as D

from django.test.utils import override_settings
from django.utils import timezone


def seed(entity, user) -> bool:
    from modules.contacts.models import Contact
    from omni.vertical import assign_number

    from . import defaults
    from . import services as s
    from .models import Campaign, CampaignCost, CampaignRecipient, ContentItem, MailingList, Segment, Subscription
    from .workflows import campaign_flow

    if Campaign.objects.filter(entity=entity).exists():
        return False
    defaults.install(entity)
    news = MailingList.objects.get(entity=entity, code="newsletter")
    offers = MailingList.objects.get(entity=entity, code="offres")
    people = [("Awa Ndiaye", "awa.ndiaye@client-demo.cm", "Douala"), ("Joseph Kamga", "j.kamga@client-demo.cm", "Douala"),
              ("Clarisse Ebogo", "clarisse@ebogo-demo.cm", "Yaoundé"), ("Ibrahim Moussa", "ibrahim@sahel-demo.cm", "Garoua"),
              ("Nadège Fouda", "n.fouda@fouda-demo.cm", "Douala"), ("Thierry Ngando", "t.ngando@ngando-demo.cm", "Kribi")]
    for name, email, city in people:
        c = Contact.objects.filter(entity=entity, email=email).first()
        if c is None:
            c = Contact(entity=entity, kind="person", name=name, email=email, city=city, created_by=user)
            c.refresh_search_keys()
            c.save()
        for lst in (news, offers) if city == "Douala" else (news,):
            Subscription.objects.get_or_create(entity=entity, mailing_list=lst, email=email, defaults={
                "contact": c, "name": name, "source": "import", "consent_at": timezone.now()})

    def new(**kw):
        c = Campaign(entity=entity, owner=user, created_by=user, **kw)
        s.validate_campaign(c)
        assign_number(c, module="marketing", setting="numbering.campaign_pattern", name="campaign")
        c.save()
        return c

    with override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
        letter = new(name="Lettre de décembre", code="lettre-decembre", mailing_list=news, ab_test=True,
                     subject="Nos nouveautés de fin d'année", subject_b="{{ first_name }}, nos offres de Noël",
                     body='Bonjour {{ first_name }},\n\nDécouvrez <a href="https://omni.cm/noel">nos offres</a>.\n\n'
                          "L'équipe {{ entity }}", objective="sales")
        Campaign.objects.filter(pk=letter.pk).update(status="approved", approved_by=user, approved_at=timezone.now())
        letter.refresh_from_db()
        campaign_flow.run(letter, "send", actor=user)
    recs = list(CampaignRecipient.objects.filter(campaign=letter).order_by("id"))
    link = letter.links.first()
    for i, rec in enumerate(recs):
        if i % 2 == 0 or rec.variant == "B":
            s.track_open(rec.token)
        if link and i in (0, 3):
            s.track_click(rec.token, link.pk)
    from modules.crm.models import Lead
    from modules.crm.workflows import lead_flow, opportunity_flow

    lead = Lead.objects.filter(entity=entity, campaign_ref=letter.code).order_by("id").first()
    if lead is not None:
        lead.expected_revenue, lead.company_name = D("1200000"), lead.company_name or "Ndiaye Distribution"
        lead.save(update_fields=["expected_revenue", "company_name"])
        lead = lead_flow.run(lead, "convert", actor=user, data={"ignore_duplicate": True})
        if lead.opportunity_id:
            opportunity_flow.run(lead.opportunity, "win", actor=user)
    CampaignCost.objects.create(entity=entity, campaign=letter, label="Création graphique", on=timezone.localdate(),
                                amount=D("75000"), created_by=user)
    s.refresh_stats(letter)
    s.pick_winner(Campaign.objects.get(pk=letter.pk), user, {})

    seg = Segment.objects.get(entity=entity, code="douala")
    invite = new(name="Invitation portes ouvertes", code="portes-ouvertes", segment=seg, mailing_list=offers,
                 template=s.MessageTemplate.objects.get(entity=entity, code="invitation"), objective="event",
                 budget=D("150000"))
    campaign_flow.run(invite, "submit", actor=user)
    soon = new(name="Lettre de janvier", code="lettre-janvier", mailing_list=news, subject="Bonne année !",
               body="Bonjour {{ first_name }},\n\nToute l'équipe vous souhaite une excellente année.")
    Campaign.objects.filter(pk=soon.pk).update(status="scheduled",
                                               scheduled_at=timezone.now() + dt.timedelta(days=8))

    today = timezone.localdate()
    items = [("Teaser des offres de Noël", "facebook", 0, "published"), ("Carrousel produits", "instagram", 2, "approved"),
             ("Article : 5 conseils pour digitaliser votre PME", "blog", 5, "in_review"),
             ("Annonce portes ouvertes", "linkedin", 9, "draft"), ("Spot radio Noël", "radio", 1, "approved"),
             ("Vidéo témoignage client", "youtube", 14, "idea"), ("Vœux de nouvel an", "x", 8, "draft")]
    for title, channel, offset, status in items:
        item = ContentItem.objects.create(entity=entity, title=title, channel=channel, author=user,
                                          publish_on=today + dt.timedelta(days=offset), created_by=user,
                                          body=f"{title} — #Omni #PME", campaign=letter if offset < 3 else None)
        if status != "idea":
            ContentItem.objects.filter(pk=item.pk).update(status=status)
    pub = ContentItem.objects.get(entity=entity, title="Teaser des offres de Noël")
    ContentItem.objects.filter(pk=pub.pk).update(published_url="https://facebook.com/omni/posts/1", reach=2400,
                                                 engagements=180)
    return True
