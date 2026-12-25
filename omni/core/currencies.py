"""ISO 4217 minor units and money rounding, shared by the finance modules (25, 26, 27)."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

# Currencies whose minor unit is not 2 (ISO 4217 list). Every other currency has 2 decimals.
_MINOR_UNITS = {
    **dict.fromkeys(["BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW", "PYG", "RWF", "UGX", "UYI", "VND",
                     "VUV", "XAF", "XOF", "XPF"], 0),
    **dict.fromkeys(["BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"], 3),
    **dict.fromkeys(["CLF", "UYW"], 4),
}


def decimals(currency: str) -> int:
    return _MINOR_UNITS.get((currency or "").upper(), 2)


def quantum(currency: str) -> Decimal:
    return Decimal(1).scaleb(-decimals(currency))


def round_money(amount: Decimal, currency: str) -> Decimal:
    return Decimal(amount).quantize(quantum(currency), rounding=ROUND_HALF_UP)


def valid_code(code: str) -> bool:
    return len(code or "") == 3 and code.isalpha() and code.isupper()


def parse_amount(value, field: str, *, allow_negative: bool = True) -> Decimal:
    """'1 234,50' / 1234.5 / '-12' → Decimal; ValidationError on the field otherwise."""
    if value in (None, ""):
        raise ValidationError({field: [_("This field is required.")]})
    try:
        amount = Decimal(str(value).replace("\u00a0", "").replace(" ", "").replace(",", "."))
    except InvalidOperation:
        raise ValidationError({field: [_("Enter an amount.")]}) from None
    if not amount.is_finite():
        raise ValidationError({field: [_("Enter an amount.")]})
    if amount < 0 and not allow_negative:
        raise ValidationError({field: [_("The amount cannot be negative.")]})
    return amount
