"""Configuration checks of module 66 (docs/03-configuration.md §3.6)."""
from django.apps import apps
from django.utils.translation import gettext_lazy as _

from omni.core.configuration import configuration_check
from omni.core.settings import get_setting

M = "microfinance"


@configuration_check(module=M, code="C01", blocking=True, fix="/apps/microfinance?r=loan-products",
                     label=_("Loan products"), message=_("Create at least one active loan product."))
def has_loan_product(entity_id: int) -> bool:
    from .models import LoanProduct
    return LoanProduct.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C02", blocking=True, fix="/apps/compliance_finance",
                     label=_("Classification scale"),
                     message=_("Install the loan classification scale of the compliance_finance pack."))
def has_scale(entity_id: int) -> bool:
    from country_packs.compliance_finance.models import LoanClass
    return LoanClass.objects.filter(entity_id=entity_id).exists()


@configuration_check(module=M, code="C03", blocking=True, fix="/apps/microfinance?r=branches", label=_("Branches"),
                     message=_("Create at least one active branch."))
def has_branch(entity_id: int) -> bool:
    from .models import Branch
    return Branch.objects.filter(entity_id=entity_id, is_active=True).exists()


@configuration_check(module=M, code="C04", blocking=False, fix="/apps/microfinance?r=accounting-rules",
                     label=_("Accounting rules"),
                     message=_("Fill in the accounts of the accounting rules: operations without accounts are not posted."))
def accounting_complete(entity_id: int) -> bool:
    if not apps.is_installed("modules.accounting"):
        return True
    from .models import AccountingRule
    return not AccountingRule.objects.filter(entity_id=entity_id, is_active=True).filter(
        debit_account="").exists() and not AccountingRule.objects.filter(
        entity_id=entity_id, is_active=True, credit_account="").exists()


@configuration_check(module=M, code="C05", blocking=True, fix="/apps/microfinance?r=cash-desks", label=_("Cash desks"),
                     message=_("Cash sessions are required (P16): create at least one cash desk."))
def has_desk(entity_id: int) -> bool:
    if not get_setting(M, "cash.require_session", entity=entity_id):
        return True
    from .models import CashDesk
    return CashDesk.objects.filter(entity_id=entity_id, is_active=True).exists()
