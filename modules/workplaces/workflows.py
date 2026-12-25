"""Life cycles of module 137 (docs/05-etats.md)."""

from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Invitation, MembershipRequest, Post, Workplace

M = "workplaces"
P = "workplaces."

declare(M, [P + "member.joined", P + "document.added", P + "message.posted"])

workplace_flow = Workflow(Workplace, M, {
    "suspend": T(("active",), "suspended", "manage_workplace", P + "workplace.suspended", "suspended_at", reason=True),
    "reactivate": T(("suspended", "archived"), "active", "manage_workplace", P + "workplace.reactivated"),
    "archive": T(("active", "suspended"), "archived", "manage_workplace", P + "workplace.archived"),
    "close": T(("archived",), "closed", "manage_workplace", P + "workplace.closed", "closed_at", reason=True),
}, guards={"suspend": s.guard_manage, "reactivate": s.guard_manage, "archive": s.guard_manage,
           "close": s.guard_close})

invitation_flow = Workflow(Invitation, M, {
    "accept": T(("pending",), "accepted", "view_workplace", P + "invitation.accepted"),
    "decline": T(("pending",), "declined", "view_workplace", P + "invitation.declined"),
    "cancel": T(("pending",), "cancelled", "view_workplace", reason=True),
}, guards={"accept": s.guard_answer, "decline": s.guard_answer, "cancel": s.guard_cancel_invitation},
    effects={"accept": s.effect_accept})

request_flow = Workflow(MembershipRequest, M, {
    "approve": T(("pending",), "approved", "view_workplace", P + "request.approved", "reviewed_at"),
    "refuse": T(("pending",), "refused", "view_workplace", P + "request.refused", "reviewed_at", reason=True),
}, guards={"approve": s.guard_review, "refuse": s.guard_review}, effects={"approve": s.effect_approve_request})

post_flow = Workflow(Post, M, {
    "publish": T(("draft",), "published", "change_post", P + "post.published", "published_at"),
    "unpublish": T(("published",), "draft", "change_post", reason=True),
}, guards={"publish": s.guard_publish_post, "unpublish": s.guard_publish_post})
