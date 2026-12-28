from unittest import mock

import pytest

from addons.notifications_push import services as s
from addons.notifications_push.models import Subscription, VapidKey
from modules.notifications.models import Notification
from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db
SUB = {"endpoint": "https://push.example/abc", "keys": {"p256dh": "BPk", "auth": "au"}}


def test_key_made_once():
    k = s.key()
    assert len(k.public_key) > 80 and s.key().pk == k.pk and VapidKey.objects.count() == 1


def test_subscription_checked():
    with pytest.raises(ValueError):
        s.subscribe(UserFactory(), {"endpoint": "http://x"})


def test_notification_pushed_title_and_link_only(django_capture_on_commit_callbacks):
    user = UserFactory()
    s.subscribe(user, SUB)
    with mock.patch("pywebpush.webpush") as wp, django_capture_on_commit_callbacks(execute=True):
        Notification.objects.create(entity=EntityFactory(), recipient=user, kind="x", event="x.y",
                                    title="Courrier à traiter", link="/correspondence/5")
    data = wp.call_args.kwargs["data"]
    assert '"Courrier \\u00e0 traiter"' in data and "/correspondence/5" in data
    assert Subscription.objects.get().last_sent_at


def test_gone_device_removed():
    from pywebpush import WebPushException
    user = UserFactory()
    sub = s.subscribe(user, SUB)
    gone = WebPushException("gone", response=mock.Mock(status_code=410))
    with mock.patch("pywebpush.webpush", side_effect=gone):
        assert s._send(sub, {"title": "t"}) is False
    assert not Subscription.objects.exists()
