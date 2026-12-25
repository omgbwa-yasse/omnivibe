"""Add-on treasury_bank_feeds — bank statements that come in by themselves, and the CAMT.053 format.

- CAMT.053 (ISO 20022 end-of-day statement) is read and handed to module 13's own import, so duplicates,
  rounding, events and automatic reconciliation stay those of the module.
- A bank account can be linked to a feed (`BankFeed`): demo, or GoCardless Bank Account Data (European
  banks, PSD2). Every 4 hours the new transactions are fetched, imported and reconciled.
"""
