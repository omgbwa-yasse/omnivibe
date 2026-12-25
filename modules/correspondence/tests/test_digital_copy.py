"""A mail with or without a digital attachment (core attachments on the mail record)."""
from django.core.files.uploadedfile import SimpleUploadedFile

from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient


def api_as(user) -> APIClient:
    """Token client: the core collaboration routes authenticate with the API token."""
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get_or_create(user=user)[0].key}")
    return c


def test_paper_mail_then_digital_copy(town, register, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    mail = register()
    assert mail.has_digital_copy is False  # paper only: allowed
    url = f"/api/v1/correspondence/mails/{mail.pk}"
    upload = SimpleUploadedFile("scan.pdf", b"%PDF-1.4", "application/pdf")
    r = api_as(town.clerk).post(f"{url}/attachments", {"file": upload})
    assert r.status_code == 201 and r.json()["attachments"][0]["name"] == "scan.pdf"
    mail.refresh_from_db()
    assert mail.has_digital_copy is True
    assert api_as(town.outsider).get(f"{url}/thread").status_code == 404  # another entity's mail


def test_register_with_flag(town, register):
    assert register(has_digital_copy=True).has_digital_copy is True
