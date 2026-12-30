from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone

from modules.office import services as office
from modules.office.models import Document as Page
from modules.workplaces.models import Document
from modules.workplaces.urls import R as SPACE_RESOURCES

from . import services as s

office.SOURCES[s.PREFIX] = office.Source(level=s.level, publish=s.publish, origin=s.origin)
for r in SPACE_RESOURCES:
    if r.model is Document:
        r.actions["edit_online"] = s.edit_online


@receiver(post_delete, sender=Document, dispatch_uid="office_workplaces_forget")
def forget(instance, **kw):
    """The live copy goes with the document of the space."""
    for page in Page.objects.filter(source=f"{s.PREFIX}:{instance.pk}"):
        page.trashed_at = timezone.now()
        office.purge(page)
