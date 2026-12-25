"""Add-on viewer: declared, installable from the marketplace, nothing on the server side."""
import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db


def test_declared_as_addon_of_documents():
    m = settings.OMNI_GRAPH.manifests["viewer"]
    assert m.kind == "addon" and "documents" in m.requires
    assert "viewer" in settings.OMNI_MODULES
