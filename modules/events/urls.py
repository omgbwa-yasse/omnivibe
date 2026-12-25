from omni.sector import module_urls

from . import services as s
from .models import Event, Ticket, TicketType

urlpatterns = module_urls("omni_events", "events", [
    (Event, "publish", s.publish), (Event, "cancel", s.cancel_event),
    (Event, "pnl", lambda ev, actor=None: s.profit_and_loss(ev)),
    (TicketType, "sell", lambda tt, actor=None, quantity=1: [t.code for t in s.sell_tickets(
        ticket_type=tt, quantity=int(quantity), actor=actor)]),
    (Ticket, "check-in", lambda t, actor=None: s.check_in(entity=t.entity, code=t.code, actor=actor)),
])
