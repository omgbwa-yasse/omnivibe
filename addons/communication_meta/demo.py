"""Demo of the add-on (called by seed_commercial_demo): a demonstration WhatsApp number and Facebook page connected
to the inbox channels, their templates, a WhatsApp conversation answered and read, one past the 24-hour window, a
Messenger and an Instagram message."""
from __future__ import annotations

import datetime as dt

from django.utils import timezone


def seed(entity, user) -> bool:
    from modules.communication import services as com
    from modules.communication.models import Conversation

    from . import services as s
    from .models import MetaAccount

    if MetaAccount.objects.filter(entity=entity).exists():
        return False
    wa = s.save_account(entity_id=entity.pk, data={"kind": "whatsapp", "name": "WhatsApp Business (démo)",
                                                    "phone_number_id": "100000000000001", "waba_id": "200000000000001",
                                                    "display_phone": "+237 699 00 00 00"})
    page = s.save_account(entity_id=entity.pk, data={"kind": "page", "name": "Page Facebook (démo)",
                                                      "page_id": "300000000000001", "instagram_id": "400000000000001"})
    for acc in (wa, page):
        s.test_connection(acc)
    s.sync_templates(wa)

    s.simulate(wa, text="Bonjour, je voudrais connaître le prix de la livraison à Yaoundé.", sender="+237 677 45 12 90",
               name="Mireille Owona")
    conv = Conversation.objects.filter(entity=entity, customer_address="+237677451290").first()
    com.reply(conv, user, {"text": "Bonjour Mireille, la livraison à Yaoundé coûte 3 500 F CFA, sous 48 h."})
    s.simulate(wa, statuses=True)                                    # delivered, then read

    s.simulate(wa, text="Merci, je vous recontacte.", sender="+237 655 30 30 30", name="Samuel Biya Ndongo")
    late = Conversation.objects.filter(entity=entity, customer_address="+237655303030").first()
    Conversation.objects.filter(pk=late.pk).update(last_inbound_at=timezone.now() - dt.timedelta(hours=30))

    s.simulate(page, text="Bonsoir, vous êtes ouverts le dimanche ?", sender="6100000000042", name="Rodrigue Mballa")
    s.simulate(page, text="Le modèle bleu existe en taille M ?", sender="17841400000077", name="Laure Tchoumi",
               platform="instagram")
    return True
