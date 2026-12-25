"""Life cycles of module 24 (docs/05-etats.md): campaign, content of the calendar."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Campaign, ContentItem

M = "marketing"
declare(M, ["marketing.recipient.unsubscribed", "marketing.lead.generated"])   # emitted outside transitions

campaign_flow = Workflow(
    Campaign,
    M,
    {
        "submit": T(("draft",), "to_approve", "change_campaign", "marketing.campaign.submitted"),
        "approve": T(("to_approve",), "approved", "approve_campaign", "marketing.campaign.approved", "approved_at"),
        "reject": T(("to_approve",), "draft", "approve_campaign", "marketing.campaign.rejected", reason=True),
        "schedule": T(("draft", "approved"), "scheduled", "send_campaign", "marketing.campaign.scheduled"),
        "unschedule": T(("scheduled",), "draft", "send_campaign"),
        "send": T(("draft", "approved", "scheduled"), "sent", "send_campaign", "marketing.campaign.sent"),
        "cancel": T(("draft", "to_approve", "approved", "scheduled"), "cancelled", "change_campaign", reason=True),
    },
    guards={"submit": s.guard_submit, "approve": s.guard_approve, "schedule": s.guard_schedule,
            "send": s.guard_send},
    effects={"send": s.effect_send},
)

content_flow = Workflow(
    ContentItem,
    M,
    {
        "start_draft": T(("idea",), "draft", "change_contentitem"),
        "submit": T(("idea", "draft"), "in_review", "change_contentitem", "marketing.content.submitted"),
        "approve": T(("in_review",), "approved", "approve_contentitem", "marketing.content.approved", "approved_at"),
        "reject": T(("in_review",), "draft", "approve_contentitem", reason=True),
        "publish": T(("idea", "draft", "approved"), "published", "publish_contentitem", "marketing.content.published"),
        "cancel": T(("idea", "draft", "in_review", "approved"), "cancelled", "change_contentitem", reason=True),
    },
    guards={"approve": s.guard_content_approve, "publish": s.guard_publish},
)
