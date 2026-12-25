from django.db import models

from omni.core.models import Entity


class Visit(models.Model):
    """The consultation opened when the patient of an appointment arrives."""

    entity = models.ForeignKey(Entity, on_delete=models.CASCADE, related_name="+")
    appointment = models.OneToOneField("omni_appointments.Appointment", on_delete=models.CASCADE, related_name="visit")
    encounter = models.OneToOneField("omni_hospital.Encounter", on_delete=models.PROTECT, related_name="visit")
    arrived_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.appointment_id} → {self.encounter_id}"
