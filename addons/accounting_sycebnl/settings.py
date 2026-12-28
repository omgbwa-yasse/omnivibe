from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check

M = "accounting_sycebnl"


@configuration_check(
    module=M,
    code="C01",
    blocking=True,
    label=_("Cash headings exist"),
    message=_("Create the headings of the cash book."),
    fix="/m/accounting_sycebnl/cash-categories",
)
def has_categories(entity_id: int) -> bool:
    from .models import CashCategory

    return CashCategory.objects.filter(entity_id=entity_id, is_active=True).exists()
