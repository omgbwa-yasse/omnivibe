import pytest

from addons.workflows_visual_editor import services as s
from addons.workflows_visual_editor.models import Layout
from modules.workflows.models import WorkflowTransition
from modules.workflows.tests.test_workflows import circuit, w  # noqa: F401
from modules.workflows.workflows import definition_flow

pytestmark = pytest.mark.django_db


def test_positions_saved_and_bpmn_written(w):  # noqa: F811
    d = circuit(w, steps=(("check", "boss"), ("pay", "clerk")), publish=False)
    a, b = list(d.steps.order_by("order"))
    WorkflowTransition.objects.create(entity=w.a, definition=d, source=a, target=b, outcome="approved")
    WorkflowTransition.objects.create(entity=w.a, definition=d, source=a, target=None, outcome="rejected")
    g = s.save_positions(d, w.boss, {str(a.pk): {"x": 100, "y": 50}, str(b.pk): {"x": 9999, "y": -5}, "999": {}})
    assert g["editable"] and g["positions"][str(b.pk)] == {"x": 4000, "y": 0}
    d.refresh_from_db()
    assert '<bpmn:userTask id="step_%d" name="Check"/>' % a.pk in d.bpmn_xml
    assert 'targetRef="end_' in d.bpmn_xml and 'bpmn:startEvent' in d.bpmn_xml
    assert Layout.objects.get(definition=d).positions[str(a.pk)] == {"x": 100, "y": 50}


def test_published_circuit_is_read_only(w):  # noqa: F811
    d = circuit(w, publish=False)
    definition_flow.run(d, "publish", actor=w.manager)
    d.refresh_from_db()
    assert s.graph(d, w.boss)["editable"] is False
    with pytest.raises(PermissionError):
        s.save_positions(d, w.boss, {})
