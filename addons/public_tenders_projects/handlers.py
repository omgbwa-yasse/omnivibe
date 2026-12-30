from modules.public_tenders.models import Contract
from modules.public_tenders.urls import R as RESOURCES

from . import services as s

for r in RESOURCES:
    if r.model is Contract:
        r.actions["create_project"] = s.create_project
        r.action_states = {**(r.action_states or {}), "create_project": (
            "awarded", "running", "suspended", "provisional")}
