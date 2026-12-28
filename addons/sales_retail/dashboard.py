from omni.vertical import Kpi, dashboard, live

from .models import Preorder

M = "sales_retail"


def _overdue(e):
    from .services import overdue_customers

    return len(overdue_customers(entity_id=e))


dashboard(
    M,
    Kpi("preorders", "Précommandes en attente", lambda e: live(Preorder, e, status="open").count()),
    Kpi("arrived", "Précommandes à remettre", lambda e: live(Preorder, e, status="arrived").count(), tone="warn"),
    Kpi("overdue", "Clients en retard de paiement", _overdue, tone="warn"),
)
