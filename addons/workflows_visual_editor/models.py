from django.db import models


class Layout(models.Model):
    """Where the steps of a circuit sit on the editor's canvas ({step id: {x, y}})."""

    definition = models.OneToOneField("omni_workflows.WorkflowDefinition", on_delete=models.CASCADE,
                                      related_name="visual_layout")
    positions = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)
