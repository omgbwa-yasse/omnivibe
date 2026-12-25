"""Bank transfer: instructions with the invoice reference; the operator records the payment by hand."""
from __future__ import annotations

from . import Checkout, Gateway, Notice, register


@register
class TransferGateway(Gateway):
    code = "transfer"
    label = "Virement bancaire"
    credentials = ()

    def checkout(self, *, payment, customer_email, return_url, notify_url) -> Checkout:
        bank = self.options.get("instructions") or "IBAN / RIB : à renseigner dans la configuration du virement."
        return Checkout(external_id=f"VIR-{payment.invoice.number}",
                        instructions=f"{bank}\nRéférence à indiquer : {payment.invoice.number}")

    def parse_notification(self, *, headers, body) -> list[Notice]:
        return []
