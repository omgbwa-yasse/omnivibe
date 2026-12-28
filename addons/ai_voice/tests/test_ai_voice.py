import pytest
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from omni.testing import EntityFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_config_follows_activation():
    on = EntityFactory(enabled_modules=["ai_assistant", "ai_voice"])
    off = EntityFactory()
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=UserFactory()).key}")
    assert c.get(f"/api/v1/ai/voice?entity={on.pk}").json() == {"enabled": True, "auto_read": False, "rate": 1.0}
    assert c.get(f"/api/v1/ai/voice?entity={off.pk}").json()["enabled"] is False
    assert APIClient().get(f"/api/v1/ai/voice?entity={on.pk}").status_code == 401
