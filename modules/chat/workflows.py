"""Life cycle of a channel (docs/05-etats.md) and events of module 15."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Channel

M = "chat"
P = "chat."

declare(M, [P + "channel.created", P + "message.posted"])

channel_flow = Workflow(Channel, M, {
    "archive_channel": T(("active",), "archived", "view_channel", P + "channel.archived", reason=True),
    "reactivate": T(("archived",), "active", "view_channel", P + "channel.reactivated"),
}, guards={"archive_channel": s.guard_channel_admin, "reactivate": s.guard_channel_admin})
