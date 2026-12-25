from django.http import JsonResponse
from django.urls import path
from django.utils import timezone

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from .models import AppointmentMessage


def messages(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
            request.user, "appointments.view", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    qs = AppointmentMessage.objects.filter(entity_id=eid).select_related("appointment__contact",
                                                                         "appointment__service")
    items = [{"id": m.pk, "kind": m.kind, "kind_label": str(m.get_kind_display()), "state": m.state,
              "state_label": str(m.get_state_display()), "customer": m.appointment.contact.name,
              "service": m.appointment.service.name,
              "start": timezone.localtime(m.appointment.start).isoformat(), "phone": m.phone, "error": m.error,
              "created_at": m.created_at.isoformat()} for m in qs[:200]]
    return JsonResponse({"items": items, "failed": qs.exclude(state="sent").count()})


urlpatterns = [path("appointments_sms/messages", messages)]
