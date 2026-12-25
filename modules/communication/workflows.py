"""Life cycles of module 73 (docs/05-etats.md): conversation, press release, announcement, plan."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Announcement, CommunicationPlan, Conversation, PressRelease

M = "communication"
declare(M, ["communication.conversation.created", "communication.message.received", "communication.message.sent",
            "communication.conversation.assigned", "communication.conversation.overdue"])

conversation_flow = Workflow(
    Conversation,
    M,
    {
        "resolve": T(("open", "pending"), "resolved", "change_conversation", "communication.conversation.resolved"),
        "reopen": T(("resolved",), "open", "change_conversation"),
        "close": T(("open", "pending", "resolved"), "closed", "close_conversation", reason=True),
    },
    guards={"resolve": s.guard_resolve},
    effects={"resolve": s.effect_resolve, "reopen": s.effect_reopen},
)

press_flow = Workflow(
    PressRelease,
    M,
    {
        "submit": T(("draft",), "in_review", "change_pressrelease"),
        "approve": T(("in_review",), "approved", "approve_pressrelease", "communication.press.approved",
                     "approved_at"),
        "reject": T(("in_review",), "draft", "approve_pressrelease", reason=True),
        "publish": T(("draft", "approved"), "published", "publish_pressrelease", "communication.press.published"),
        "cancel": T(("draft", "in_review", "approved"), "cancelled", "change_pressrelease", reason=True),
    },
    guards={"approve": s.guard_press_approve, "publish": s.guard_publish},
    effects={"publish": s.effect_publish},
)

announcement_flow = Workflow(
    Announcement,
    M,
    {
        "publish": T(("draft",), "published", "publish_announcement", "communication.announcement.published"),
        "withdraw": T(("published",), "draft", "publish_announcement", reason=True),
        "file": T(("draft", "published"), "archived", "publish_announcement"),
    },
    guards={"publish": s.guard_announce},
    effects={"publish": s.effect_announce},
)

plan_flow = Workflow(
    CommunicationPlan,
    M,
    {
        "activate": T(("draft",), "active", "change_communicationplan"),
        "close": T(("active",), "closed", "change_communicationplan"),
    },
)
