from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check


@configuration_check(module="compliance_finance", code="C01", blocking=True,
                     label=_("The classification scale covers every arrears"),
                     message=_("The loan classification scale must start at 0 days and end without upper bound."),
                     fix="/m/compliance_finance/loan-classes")
def scale_complete(entity_id: int) -> bool:
    from .models import LoanClass
    classes = list(LoanClass.objects.filter(entity_id=entity_id).order_by("min_days"))
    if not classes or classes[0].min_days != 0 or classes[-1].max_days is not None:
        return False
    return all(a.max_days is not None and b.min_days == a.max_days + 1 for a, b in zip(classes, classes[1:]))


@configuration_check(module="compliance_finance", code="C02", blocking=False,
                     label=_("The usury rate in force is recorded"),
                     message=_("Record the usury rate published for the current period."),
                     fix="/m/compliance_finance/usury-rates")
def usury_recorded(entity_id: int) -> bool:
    from .models import UsuryRate
    return UsuryRate.objects.filter(entity_id=entity_id).exists()
