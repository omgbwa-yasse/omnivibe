from django.db import models
from omni.vertical import VModel


class AssociationMetric(VModel):
    association = models.ForeignKey("omni_associations.Association", on_delete=models.CASCADE, related_name="+")
    period = models.CharField(max_length=7)
    member_count = models.PositiveIntegerField(default=0)
    dues_up_to_date = models.PositiveIntegerField(default=0)
    meeting_participation = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    solidarity_paid = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    project_spent = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        ordering = ["-period"]
        constraints = [models.UniqueConstraint(fields=["association", "period"], name="assoc_metric_period_once")]
