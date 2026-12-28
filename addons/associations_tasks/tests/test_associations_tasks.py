import pytest

from addons.associations_tasks.models import AssociationTask
from modules.associations.models import Association, AssociationType
from modules.tasks.models import Task
from omni.vertical_testing import world


@pytest.fixture
def w(db):
    w = world("associations")
    w.association = Association.objects.create(
        entity=w.a,
        code="ASS-TASK",
        name="Association tâches",
        type=AssociationType.objects.get(entity=w.a, code="quartier"),
        legal_form="de_facto",
    )
    w.task = Task.objects.create(
        entity=w.a,
        title="Préparer l'activité",
        description="Préparer les participants et le matériel.",
        created_by=w.manager,
    )
    return w


@pytest.mark.django_db
def test_task_link_is_unique_and_kept_in_the_association(w):
    link = AssociationTask.objects.create(
        entity=w.a,
        association=w.association,
        task=w.task,
        role="Pilote",
    )
    assert link.pk
    with pytest.raises(Exception):
        AssociationTask.objects.create(
            entity=w.a,
            association=w.association,
            task=w.task,
        )
