import json

import pytest

from omni.core.models import Entity, Organisation

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(client, django_user_model):
    """An administrator (superuser) client: these tests cover the entity API itself."""
    client.force_login(django_user_model.objects.create_superuser("admin", "a@example.cm", "pass"))
    return client


@pytest.fixture
def entities():
    org = Organisation.objects.create(name="Groupe Omni")
    Entity.objects.create(organisation=org, name="Agence Douala", country="CM", currency="XAF")
    Entity.objects.create(organisation=org, name="Agence Yaoundé", country="CM", currency="XAF")
    Entity.objects.create(organisation=org, name="Bureau Ottawa", country="CA", currency="CAD")


def test_modules_lists_registry(client, settings):
    """The API lists exactly the loaded modules (OMNI_ENABLED_MODULES may restrict them)."""
    body = client.get("/api/v1/modules").json()
    names = [m["name"] for m in body["data"]]
    assert names == list(settings.OMNI_MODULES) and body["total"] == len(names)
    assert "contacts" in names


def test_entities_offset_pagination_and_django_filters(client, entities):
    body = client.get("/api/v1/entities?country=CM&ordering=-name&limit=1&offset=0").json()
    assert body["total"] == 2 and body["limit"] == 1
    assert body["data"][0]["name"] == "Agence Yaoundé"
    body = client.get("/api/v1/entities?name__icontains=ottawa").json()
    assert [e["currency"] for e in body["data"]] == ["CAD"]
    assert client.get("/api/v1/entities?password=x").status_code == 400


def test_entity_create_and_detail(client):
    r = client.post("/api/v1/entities", json.dumps({"name": "Agence Garoua", "country": "CM",
                    "currency": "XAF"}), content_type="application/json")
    assert r.status_code == 201
    assert client.get(f"/api/v1/entities/{r.json()['id']}").json()["name"] == "Agence Garoua"
    assert client.get("/api/v1/entities/9999").status_code == 404


def test_authentication_required(db):
    from django.test import Client
    assert Client().get("/api/v1/modules").status_code == 401


def test_login_returns_token_usable_on_the_api(db, django_user_model):
    from django.test import Client
    django_user_model.objects.create_user("clerk", password="s3cret-pass")
    anon = Client()
    assert anon.post("/api/v1/auth/login", {"username": "clerk", "password": "bad"},
                     content_type="application/json").status_code == 422
    token = anon.post("/api/v1/auth/login", {"username": "clerk", "password": "s3cret-pass"},
                      content_type="application/json").json()["token"]
    assert Client().get("/api/v1/modules", HTTP_AUTHORIZATION=f"Token {token}").status_code == 200
    me = Client().get("/api/v1/auth/me", HTTP_AUTHORIZATION=f"Token {token}").json()
    assert me["username"] == "clerk" and me["entity_ids"] == []


def test_user_only_sees_entities_with_a_right(db, entities, django_user_model):
    from django.test import Client
    from rest_framework.authtoken.models import Token

    from omni.core.models import Grant
    user = django_user_model.objects.create_user("agent", password="x")
    douala = Entity.objects.get(name="Agence Douala")
    Grant.objects.create(user=user, entity=douala, permission="correspondence.view_mail")
    token = Token.objects.create(user=user).key
    body = Client().get("/api/v1/entities", HTTP_AUTHORIZATION=f"Token {token}").json()
    assert [e["name"] for e in body["data"]] == ["Agence Douala"]
