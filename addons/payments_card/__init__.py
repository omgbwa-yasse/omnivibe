"""Add-on payments_card — the payment link of payments_mobile_money can also be paid by bank card.

The customer, on /payer/<token>, chooses « Payer par carte »: a checkout is opened at the card provider
(CinetPay or Stripe), who takes the card on its own pages (Omni never sees a card number). The answer is
read back from the provider (on return, on its notification, every 2 minutes with mobile_money_refresh's
schedule), and the payment is confirmed in module Payments by the same robot account as mobile money.
"""
