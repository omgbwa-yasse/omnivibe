from django.db import models


class HazardEquipment(models.Model):
    """A hazard of the risk register tied to a maintenance equipment, and the work orders made for it."""

    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    hazard = models.OneToOneField("omni_ohs.Hazard", on_delete=models.CASCADE, related_name="maintenance")
    equipment = models.ForeignKey("omni_maintenance.Equipment", on_delete=models.PROTECT, related_name="hazards")
    work_order_ids = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.hazard_id} → {self.equipment_id}"
