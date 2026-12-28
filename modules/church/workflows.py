from omni.vertical import T, Workflow

from . import services as s
from .models import Appointment, Campaign, Contribution, Enrollment, Member, PrayerRequest, Testimony

M = "church"

member_flow = Workflow(
    Member,
    M,
    {
        "attend": T(("visitor",), "regular", "change_member"),
        "admit": T(("visitor", "regular", "inactive"), "member", "admit_member", "church.member.admitted"),
        "deactivate": T(("member", "regular"), "inactive", "change_member", reason=True),
        "reactivate": T(("inactive",), "member", "change_member"),
        "transfer": T(
            ("member", "regular", "inactive", "visitor"),
            "transferred",
            "admit_member",
            "church.member.transferred",
            reason=True,
        ),
        "decease": T(
            ("member", "regular", "inactive", "visitor"), "deceased", "admit_member", "church.member.deceased"
        ),
    },
    guards={"admit": s.guard_admit},
    effects={"transfer": s.effect_leave, "decease": s.effect_leave},
)
gift_flow = Workflow(
    Contribution,
    M,
    {
        "cancel": T(("recorded",), "cancelled", "cancel_contribution", "church.gift.cancelled", reason=True),
    },
    effects={"cancel": s.effect_cancel_gift},
)
prayer_flow = Workflow(
    PrayerRequest,
    M,
    {
        "answer": T(("open",), "answered", "change_prayerrequest"),
        "close": T(("open",), "closed", "change_prayerrequest"),
    },
)
enrollment_flow = Workflow(
    Enrollment, M, {"drop": T(("running",), "dropped", "change_enrollment", reason=True)},
)
appointment_flow = Workflow(
    Appointment,
    M,
    {
        "hold": T(("booked",), "done", "change_appointment"),
        "cancel": T(("booked",), "cancelled", "change_appointment"),
        "no_show": T(("booked",), "no_show", "change_appointment"),
    },
)
campaign_flow = Workflow(Campaign, M, {"close": T(("open",), "closed", "change_campaign", "church.campaign.closed")})
testimony_flow = Workflow(
    Testimony,
    M,
    {
        "publish": T(("submitted",), "published", "publish_testimony", "church.testimony.published"),
        "reject": T(("submitted",), "rejected", "publish_testimony", reason=True),
    },
)
