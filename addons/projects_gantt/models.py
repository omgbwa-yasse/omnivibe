"""Planning of the project tasks: dates of each task, and finish-to-start dependencies."""
from django.db import models
from django.db.models import F, Q


class Schedule(models.Model):
    link = models.OneToOneField("omni_projects.ProjectTask", on_delete=models.CASCADE, related_name="gantt")
    start_on = models.DateField()
    end_on = models.DateField()
    progress = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(end_on__gte=F("start_on")), name="gantt_end_after_start"),
                       models.CheckConstraint(condition=Q(progress__lte=100), name="gantt_progress_max")]

    def __str__(self) -> str:
        return f"{self.start_on} → {self.end_on}"


class Dependency(models.Model):
    predecessor = models.ForeignKey("omni_projects.ProjectTask", on_delete=models.CASCADE, related_name="+")
    successor = models.ForeignKey("omni_projects.ProjectTask", on_delete=models.CASCADE, related_name="+")
    lag_days = models.SmallIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["predecessor", "successor"], name="gantt_dep_once"),
                       models.CheckConstraint(condition=~Q(predecessor=F("successor")), name="gantt_dep_not_self")]

    def __str__(self) -> str:
        return f"{self.predecessor_id} → {self.successor_id}"
