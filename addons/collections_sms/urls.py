from django.http import JsonResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from . import services as s
from .models import SmsReminder


def _row(r: SmsReminder) -> dict:
    rem = r.reminder
    return {"id": r.pk, "case_id": str(rem.case_id), "customer": rem.case.partner_name, "level": rem.level,
            "amount": str(rem.amount), "channel": r.channel, "phone": r.phone, "state": r.state,
            "state_label": str(r.get_state_display()), "error": r.error, "has_link": bool(r.link),
            "attempts": r.attempts, "updated_at": r.updated_at.isoformat()}


def messages(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
            request.user, "collections.view_collections", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    qs = SmsReminder.objects.filter(entity_id=eid).select_related("reminder__case")
    rows = sorted(qs[:200], key=lambda r: (r.state == "sent", -r.updated_at.timestamp()))
    return JsonResponse({"items": [_row(r) for r in rows], "failed": qs.exclude(state="sent").count()})


@csrf_exempt
def retry(request, pk: int):
    if denied := _auth(request):
        return denied
    if request.method != "POST":
        return JsonResponse({"message": "Method not allowed"}, status=405)
    row = SmsReminder.objects.filter(pk=pk, entity__in=accessible_entities(request.user)).select_related(
        "reminder__case").first()
    if row is None:
        return JsonResponse({"message": "Not found"}, status=404)
    if not has_perm(request.user, "collections.manage", entity_id=row.entity_id):
        return JsonResponse({"message": "Forbidden"}, status=403)
    return JsonResponse(_row(s.deliver(row.reminder)))


urlpatterns = [path("collections_sms/messages", messages),
               path("collections_sms/messages/<int:pk>/retry", retry)]
