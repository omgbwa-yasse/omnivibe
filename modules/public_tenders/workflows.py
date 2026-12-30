"""Life cycles of module 148 (docs/05-etats.md)."""
from omni.vertical import T, Workflow, declare

from . import services as s
from .models import Appeal, Bid, Contract, Guarantee, Notice, Piece, Statement

M, P = s.M, s.P
declare(M, [P + "contract.moved"])

notice_flow = Workflow(Notice, M, {
    "follow": T(("new", "ignored"), "followed", "change_notice"),
    "ignore": T(("new", "followed"), "ignored", "change_notice", reason=True),
    "cancel": T(("new", "followed", "answered", "ignored"), "cancelled", "change_notice", P + "notice.cancelled",
                reason=True),
})

bid_flow = Workflow(Bid, M, {
    "ask": T(("study",), "decision", "change_bid", P + "bid.decision_asked"),
    "go": T(("decision",), "preparing", "decide_bid", P + "bid.go"),
    "no_go": T(("study", "decision"), "declined", "decide_bid", P + "bid.no_go", reason=True),
    "ready": T(("preparing",), "ready", "change_bid"),
    "reopen": T(("ready",), "preparing", "change_bid"),
    "submit": T(("ready",), "submitted", "submit_bid", P + "bid.submitted"),
    "win": T(("submitted",), "won", "submit_bid", P + "bid.won"),
    "lose": T(("submitted",), "lost", "submit_bid", P + "bid.lost"),
    "cancel": T(("study", "decision", "preparing", "ready", "submitted"), "cancelled", "decide_bid",
                P + "bid.cancelled", reason=True),
}, guards={"ask": s.guard_ask, "go": s.guard_go, "no_go": s.guard_decide, "ready": s.guard_ready,
           "submit": s.guard_submit, "win": s.guard_win, "lose": s.guard_lose},
    effects={"go": s.effect_go, "no_go": s.effect_no_go, "submit": s.effect_submit, "win": s.effect_win,
             "lose": s.effect_lose, "cancel": s.effect_cancel})

piece_flow = Workflow(Piece, M, {
    "ready": T(("todo",), "ready", "change_piece"),
    "approve": T(("ready",), "approved", "check_piece"),
    "redo": T(("ready", "approved", "skipped"), "todo", "change_piece"),
    "skip": T(("todo",), "skipped", "check_piece", reason=True),
}, guards={"ready": s.guard_piece_ready, "approve": s.guard_piece_approve, "redo": s.guard_piece,
           "skip": s.guard_piece})

guarantee_flow = Workflow(Guarantee, M, {
    "issue": T(("requested",), "issued", "change_guarantee"),
    "deliver": T(("issued",), "delivered", "change_guarantee"),
    "release": T(("issued", "delivered"), "released", "change_guarantee", P + "guarantee.released"),
    "call": T(("issued", "delivered"), "called", "change_guarantee", P + "guarantee.called", reason=True),
    "cancel": T(("requested",), "cancelled", "change_guarantee", reason=True),
}, guards={"issue": s.guard_issue}, effects={"release": s.effect_release})

appeal_flow = Workflow(Appeal, M, {
    "send": T(("draft",), "sent", "submit_bid", P + "appeal.sent"),
    "accept": T(("sent",), "accepted", "submit_bid", reason=True),
    "reject": T(("sent",), "rejected", "submit_bid", reason=True),
}, guards={"send": s.guard_appeal}, effects={"send": s.effect_appeal_sent})

contract_flow = Workflow(Contract, M, {
    "terminate": T(("awarded", "running", "suspended"), "terminated", "decide_bid", P + "contract.terminated",
                   reason=True),
})

statement_flow = Workflow(Statement, M, {
    "send": T(("draft",), "sent", "change_statement", P + "statement.sent", "sent_on"),
    "approve": T(("sent",), "approved", "change_statement", P + "statement.approved", "approved_on"),
    "pay": T(("approved",), "paid", "change_statement", P + "statement.paid", "paid_on"),
    "reject": T(("sent",), "rejected", "change_statement", reason=True),
}, effects={"pay": s.effect_paid})
