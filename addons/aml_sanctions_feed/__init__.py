"""Add-on aml_sanctions_feed — the UN, EU and OFAC sanctions lists kept up to date in the AML pack.

Each list is downloaded from its official publisher (or a small fictitious list with the demo provider), read
with a streaming XML parser and written into the pack's watchlists `un`, `eu`, `ofac`. The pack's screening
(`compliance_aml.screen_name`) then applies them before every transfer, exchange and change of receiver of
module 98 — and of every other module that calls it.
"""
