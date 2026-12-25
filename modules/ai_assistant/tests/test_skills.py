"""Module 8 — skills: system, personal (written or imported), shared with the organization, editors."""
from __future__ import annotations

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from modules.ai_assistant import services as svc
from modules.ai_assistant import skills
from modules.ai_assistant.models import Skill

pytestmark = pytest.mark.django_db

SKILL_MD = b"""---
name: note-de-synthese
description: Rediger une note de synthese pour le maire.
---
# Note de synthese
Toujours commencer par la decision attendue.
"""


def write(org, user=None, scope="personal", name="relance"):
    return skills.create(user=user or org.user, entity_id=org.entity.pk, name=name, scope=scope,
                         description="Relancer un fournisseur en retard.", content="Ton ferme, délai de 8 jours.")


def test_personal_skill_is_private_and_shared_is_seen_by_all(org):
    mine = write(org)
    assert not skills.visible(org.reader, org.entity.pk).filter(pk=mine.pk).exists()
    skills.update(mine, user=org.user, scope="shared")
    assert skills.visible(org.reader, org.entity.pk).filter(pk=mine.pk).exists()
    with pytest.raises(PermissionDenied):
        skills.update(mine, user=org.reader, content="changé")


def test_owner_grants_edit_rights_on_a_shared_skill(org):
    s = write(org, scope="shared")
    with pytest.raises(PermissionDenied):
        skills.set_editors(s, user=org.reader, user_ids=[org.reader.pk])
    skills.set_editors(s, user=org.user, user_ids=[org.reader.pk])
    skills.update(s, user=org.reader, content="Ton courtois, délai de 15 jours.")
    with pytest.raises(PermissionDenied):            # an editor changes the content, not the visibility
        skills.update(s, user=org.reader, scope="personal")
    skills.update(s, user=org.user, scope="personal")   # private again: editors removed
    assert not s.editors.exists()


def test_rights_only_on_a_shared_skill_and_system_names_reserved(org):
    with pytest.raises(ValidationError):
        skills.set_editors(write(org), user=org.user, user_ids=[org.reader.pk])
    with pytest.raises(ValidationError):
        write(org, name="compte-rendu-reunion")
    with pytest.raises(ValidationError):
        skills.create(user=org.user, entity_id=org.entity.pk, name="x", description="d",
                      content="le mot de passe est 1234")


def test_import_skill_md(org):
    s = skills.import_file(user=org.user, entity_id=org.entity.pk, filename="SKILL.md", data=SKILL_MD)
    assert (s.name, s.description) == ("note-de-synthese", "Rediger une note de synthese pour le maire.")
    assert s.content.startswith("# Note de synthese") and "---" not in s.content
    with pytest.raises(ValidationError):
        skills.import_file(user=org.user, entity_id=org.entity.pk, filename="a.exe", data=b"x")


def test_model_sees_names_then_reads_content(org):
    write(org)
    other = write(org, user=org.admin, scope="shared", name="accueil")
    line = skills.index_line(org.user, org.entity.pk)
    assert "compte-rendu-reunion" in line and "relance" in line and f"{other.owner.get_username()}/accueil" in line
    assert "délai de 8 jours" not in line                                   # contents are read on demand
    assert "délai de 8 jours" in skills.run(user=org.user, entity_id=org.entity.pk, command="skill get relance")
    assert "Tableau final" in skills.run(user=org.user, entity_id=org.entity.pk,
                                         command="skill get compte-rendu-reunion")
    conv = svc.start_conversation(user=org.user, entity_id=org.entity.pk)
    assert "relance" in svc._history(conv)[0]["content"]


def test_api_lists_imports_and_grants(org):
    api = APIClient()
    api.force_authenticate(org.user)
    e = org.entity.pk
    r = api.post("/api/v1/ai/skills", {"entity": e, "file": SimpleUploadedFile("SKILL.md", SKILL_MD)},
                 format="multipart")
    assert r.status_code == 201, r.content
    sid = r.json()["id"]
    assert api.patch(f"/api/v1/ai/skills/{sid}", {"scope": "shared"}, format="json").status_code == 200
    r = api.put(f"/api/v1/ai/skills/{sid}/editors", {"user_ids": [org.reader.pk]}, format="json")
    assert r.json()["editors"][0]["id"] == org.reader.pk
    lists = api.get(f"/api/v1/ai/skills?entity={e}").json()
    assert len(lists["system"]) == len(skills.SYSTEM) and lists["shared"][0]["is_owner"]
    other = APIClient()
    other.force_authenticate(org.reader)
    seen = other.get(f"/api/v1/ai/skills?entity={e}").json()["shared"][0]
    assert seen["can_edit"] and not seen["is_owner"] and seen["editors"] == []
    assert other.delete(f"/api/v1/ai/skills/{sid}").status_code == 403
    assert Skill.objects.filter(pk=sid).exists()
