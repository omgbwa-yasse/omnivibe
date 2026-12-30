from modules.associations.workflows import election_flow
from omni.vertical import T, Workflow

from . import services as s
from .models import OnlineBallot

M = "associations_elections"
ballot_flow = Workflow(
    OnlineBallot,
    M,
    {
        "open": T(("draft",), "open", "change_onlineballot"),
        "close": T(("open",), "closed", "change_onlineballot"),
        "cancel": T(("draft", "open"), "cancelled", "change_onlineballot", reason=True),
    },
    guards={"open": s.guard_open, "close": s.guard_close},
    effects={"open": s.effect_open, "close": s.effect_close},
)

_proclaim = election_flow.guards["proclaim"]


def guard_proclaim(election, actor, data) -> None:
    """The results wait for the count of the online ballot."""
    s.check_proclaim(election)
    _proclaim(election, actor, data)


election_flow.guards["proclaim"] = guard_proclaim
