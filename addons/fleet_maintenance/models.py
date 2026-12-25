from django.db import models

from modules.fleet.models import Service
from modules.maintenance.models import WorkOrder


class Job(models.Model):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="maintenance_jobs")
    work_order = models.OneToOneField(WorkOrder, on_delete=models.CASCADE, related_name="fleet_job")
    entity_id = models.IntegerField(db_index=True)
    state = models.CharField(max_length=10, default="open")  # open | done | cancelled
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.service} → {self.work_order}"
