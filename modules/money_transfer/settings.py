"""Configuration checks of module 98."""
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "money_transfer"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/money_transfer/agents", label=_("Agents"),
                     message=_("Create at least one active agent that can send."))
def has_agent(entity_id: int) -> bool:
    from .models import Agent
    return Agent.objects.filter(entity_id=entity_id, status="active", can_send=True).exists()


@configuration_check(module=M, code="C02", blocking=True, fix="/apps/money_transfer/corridors",
                     label=_("Corridors and fees"), message=_("Each active corridor needs a fee grid."))
def corridors_priced(entity_id: int) -> bool:
    from .models import Corridor
    active = Corridor.objects.filter(entity_id=entity_id, is_active=True)
    return active.exists() and not active.filter(fees__isnull=True).exists()


@configuration_check(module=M, code="C03", blocking=True, fix="/apps/money_transfer/rates", label=_("Rates"),
                     message=_("Publish a rate for every corridor whose currencies differ."))
def rates_published(entity_id: int) -> bool:
    from .models import Corridor, ExchangeRate
    for c in Corridor.objects.filter(entity_id=entity_id, is_active=True).exclude(
            send_currency=models_f("receive_currency")):
        pairs = ExchangeRate.objects.filter(entity_id=entity_id, published_by__isnull=False)
        if not (pairs.filter(base=c.send_currency, quote=c.receive_currency).exists()
                or pairs.filter(base=c.receive_currency, quote=c.send_currency).exists()):
            return False
    return True


def models_f(name):
    from django.db.models import F
    return F(name)


@configuration_check(module=M, code="C04", blocking=False, fix="/apps/compliance_aml", label=_("Watchlists"),
                     message=_("Load at least one sanctions list in the AML pack."))
def has_watchlist(entity_id: int) -> bool:
    from country_packs.compliance_aml.models import Watchlist
    return Watchlist.objects.filter(entity_id=entity_id, kind="sanctions", is_active=True).exists()
