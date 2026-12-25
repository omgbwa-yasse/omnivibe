from django.db import models


class Link(models.Model):
    """One fixed asset ↔ one maintenance equipment."""

    entity = models.ForeignKey("omni_core.Entity", on_delete=models.CASCADE, related_name="+")
    asset = models.OneToOneField("omni_fixed_assets.Asset", on_delete=models.CASCADE, related_name="maintenance_link")
    equipment = models.OneToOneField(
        "omni_maintenance.Equipment", on_delete=models.PROTECT, related_name="fixed_asset_link"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.asset_id} ↔ {self.equipment_id}"
