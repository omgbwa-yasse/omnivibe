"""Configuration checks of module 65 (docs/03-configuration.md §3.6)."""

from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "freight_forwarding"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    fix="/apps/freight_forwarding?r=incoterms",
    label=_("Incoterms 2020"),
    message=_("Load the 11 Incoterms 2020 rules."),
)
def has_incoterms(entity_id: int) -> bool:
    from .models import Incoterm

    return Incoterm.objects.filter(entity_id=entity_id, is_active=True).count() >= 11


@configuration_check(
    module=M,
    code="C02",
    blocking=True,
    fix="/apps/freight_forwarding?r=regimes",
    label=_("Customs regimes"),
    message=_("Create at least one customs regime with its documents."),
)
def has_regime(entity_id: int) -> bool:
    from .models import CustomsRegime

    return CustomsRegime.objects.filter(entity_id=entity_id, is_active=True, required_documents__isnull=False).exists()


@configuration_check(
    module=M,
    code="C03",
    blocking=False,
    fix="/apps/freight_forwarding?r=terminals",
    label=_("Terminals"),
    message=_("Enter the storage tariff of your terminals."),
)
def has_terminal(entity_id: int) -> bool:
    from .models import Terminal

    return Terminal.objects.filter(entity_id=entity_id, is_active=True).exists()
