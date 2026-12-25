from django.db import models


class Mirror(models.Model):
    task_id = models.CharField(max_length=64, unique=True)
    event = models.OneToOneField("omni_calendar.Event", on_delete=models.CASCADE, related_name="task_mirror")

    def __str__(self) -> str:
        return f"{self.task_id} → {self.event_id}"
