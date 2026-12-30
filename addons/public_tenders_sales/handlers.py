from modules.public_tenders.models import Contract, Statement
from modules.public_tenders.urls import R as RESOURCES

from . import services as s

for r in RESOURCES:
    if r.model is Statement:
        r.actions["invoice"] = s.invoice
        r.action_states = {**(r.action_states or {}), "invoice": ("approved", "paid")}
    elif r.model is Contract:
        r.actions["invoice_retention"] = s.invoice_retention
        r.action_states = {**(r.action_states or {}), "invoice_retention": ("closed",)}
