import datetime as dt

import pytest
from django.utils import timezone

from addons.communication_meta.services import save_account
from addons.marketing_social_publish import services as s
from addons.marketing_social_publish.models import Publication
from modules.marketing.models import ContentItem
from omni.core.settings import set_setting
from omni.sector import RuleError
from omni.testing import UserFactory
from omni.vertical_testing import world

pytestmark = pytest.mark.django_db


def test_schedule_and_publish_in_demo():
    w = world("marketing", "communication")
    set_setting("marketing", "approval.content_required", False, actor=UserFactory(is_superuser=True), target_id=w.a.pk)
    acc = save_account(entity_id=w.a.id, data={"kind": "page", "name": "Page Omni", "provider": "demo",
                                               "page_id": "123", "instagram_id": ""})
    today = timezone.localdate()
    c = ContentItem.objects.create(entity=w.a, title="Promo", channel="facebook", publish_on=today,
                                   publish_time=dt.time(8, 0), body="Offre de Noël", author=w.manager)
    ig = ContentItem.objects.create(entity=w.a, title="Visuel", channel="instagram", publish_on=today, body="x",
                                    author=w.manager)
    with pytest.raises(RuleError):
        Publication.objects.create(content=ig, account=acc, scheduled_by=w.manager)    # no Instagram, no visual
    pub = Publication.objects.create(content=c, account=acc, scheduled_by=w.manager)
    assert s.due(now=timezone.now().replace(hour=7, minute=0)) == 0 or pub.state == "scheduled"
    s.due(now=timezone.localtime().replace(hour=23, minute=0))
    pub.refresh_from_db(); c.refresh_from_db()
    assert pub.state == "published" and pub.post_id.startswith("DEMO_")
    assert c.status == "published" and "facebook.com" in c.published_url
