from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.core.permissions import accessible_entities, has_perm

from .models import TicketLink


def links(request):
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity") or 0)
    except ValueError:
        eid = 0
    if not accessible_entities(request.user).filter(pk=eid).exists() or not has_perm(
            request.user, "helpdesk.handle", entity_id=eid):
        return JsonResponse({"message": "Forbidden"}, status=403)
    qs = TicketLink.objects.filter(entity_id=eid).select_related("conversation__channel", "ticket")[:200]
    return JsonResponse({"items": [{"ticket_id": str(x.ticket_id), "ticket": x.ticket.number, "status": x.ticket.status,
                                    "conversation_id": x.conversation_id, "conversation": x.conversation.number,
                                    "channel": x.conversation.channel.kind,
                                    "customer": x.conversation.customer_name or x.conversation.customer_address}
                                   for x in qs]})


urlpatterns = [path("helpdesk_email_whatsapp/links", links)]
