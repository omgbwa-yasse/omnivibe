"""Demo of the add-on (called by seed_commercial_demo): posts out on Facebook and Instagram, one waiting, comments."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone


def seed(entity, user) -> bool:
    from addons.communication_meta.models import MetaAccount
    from modules.marketing.models import ContentItem

    from . import services as s
    from .models import Publication

    acc = MetaAccount.objects.filter(entity=entity, kind="page", provider="demo", is_active=True).first()
    if acc is None or Publication.objects.filter(entity=entity).exists():
        return False
    today = timezone.localdate()

    def post(title, body, on, networks, image="", tags=""):
        # Approved beforehand: the demo entity may require the approval of its contents.
        item = ContentItem.objects.create(entity=entity, title=title, body=body, hashtags=tags, channel=networks[0],
                                          asset_url=image, publish_on=on, publish_time=dt.time(9, 0), author=user,
                                          created_by=user, status="approved")
        return [Publication.objects.create(content=item, account=acc, network=n, scheduled_by=user, created_by=user)
                for n in networks]

    image = "https://picsum.photos/seed/omni/1080/1080"
    fb, ig = [s.publish_now(p) for p in post(
        "Nouvelle collection", "La nouvelle collection est arrivée ! Livraison à Douala et Yaoundé.", today,
        ["facebook", "instagram"], image, "#Douala #Nouveauté")]
    post("Horaires de fin d'année", "Nous restons ouverts jusqu'au 31 décembre à 18 h.", today + dt.timedelta(days=2),
         ["facebook"])
    c = s.simulate_comment(fb, name="Mireille Owona", text="Bonjour, quel est le prix du modèle bleu ?")
    s.reply(c, actor=user, text="Bonjour Mireille, il est à 15 000 F CFA. Laissez-nous votre numéro pour la livraison.")
    s.simulate_comment(fb, name="Samuel Ndongo", text="Je suis intéressé, appelez-moi au 677 45 12 90.")
    s.simulate_comment(ig, name="laure.tchoumi", text="Vous livrez à Bafoussam ?")
    return True
