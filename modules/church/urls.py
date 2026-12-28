from omni.vertical import VResource

from . import services as s
from .models import (
    Attendance,
    Contribution,
    Fund,
    Group,
    GroupKind,
    GroupMembership,
    Household,
    Member,
    PastoralVisit,
    Pledge,
    PrayerRequest,
    SacramentRecord,
    SacramentType,
    Service,
    ServiceType,
)
from .models import (
    Appointment,
    Campaign,
    CellReport,
    ChurchTransfer,
    CounselingNote,
    Enrollment,
    FollowUp,
    IntegrationPath,
    IntegrationStep,
    Intercession,
    Oikos,
    Sermon,
    ServiceItem,
    StepProgress,
    Testimony,
)
from .workflows import (
    appointment_flow,
    campaign_flow,
    enrollment_flow,
    gift_flow,
    member_flow,
    prayer_flow,
    testimony_flow,
)

M = "church"
R = []
REF = ["id", "entity_id", "code", "name", "order", "is_active"]
REFW = ["code", "name", "order", "is_active"]


def res(**kw):
    kw.setdefault("filters", set())
    R.append(VResource(module=M, **kw))
    return R[-1]


res(model=GroupKind, endpoint=f"{M}/group-kinds", label="Types de groupes", fields=REF, writable=REFW, ordering="order")
res(
    model=SacramentType,
    endpoint=f"{M}/sacrament-types",
    label="Sacrements et actes",
    fields=REF + ["once", "prefix"],
    writable=REFW + ["once", "prefix"],
    ordering="order",
)
res(
    model=ServiceType,
    endpoint=f"{M}/service-types",
    label="Types de cultes",
    fields=REF,
    writable=REFW,
    ordering="order",
)
res(
    model=Fund,
    endpoint=f"{M}/funds",
    label="Fonds et affectations",
    fields=REF + ["is_tithe", "account_code"],
    writable=REFW + ["is_tithe", "account_code"],
    ordering="order",
    actions={"post_to_accounting": s.post_to_accounting},
)
res(
    model=Member,
    endpoint=f"{M}/members",
    label="Membres",
    group="Communauté",
    workflow=member_flow,
    validate=s.validate_member,
    fields=[
        "id",
        "entity_id",
        "number",
        "contact_id",
        "household_id",
        "household_role",
        "sex",
        "birth_date",
        "first_visit",
        "joined_on",
        "previous_church",
        "occupation",
        "skills",
        "status",
        "status_reason",
    ],
    writable=[
        "contact_id",
        "household_id",
        "household_role",
        "sex",
        "birth_date",
        "first_visit",
        "previous_church",
        "occupation",
        "skills",
    ],
    filters={"number", "household_id", "sex"},
    actions={"attestation": s.attestation, "giving_statement": s.giving_statement, "start_path": s.start_path,
             "transfer_to_church": s.transfer_to_church},
    action_states={"attestation": ["member"], "transfer_to_church": ["member", "regular", "inactive", "visitor"]},
)
res(
    model=Household,
    endpoint=f"{M}/households",
    label="Foyers",
    group="Communauté",
    fields=["id", "entity_id", "name", "address", "phone"],
    writable=["name", "address", "phone"],
    ordering="name",
)
res(
    model=Group,
    endpoint=f"{M}/groups",
    label="Groupes et ministères",
    group="Communauté",
    fields=["id", "entity_id", "code", "name", "kind_id", "leader_id", "meeting", "is_active"],
    writable=["code", "name", "kind_id", "leader_id", "meeting", "is_active"],
    filters={"code"},
    ordering="name",
)
res(
    model=GroupMembership,
    endpoint=f"{M}/group-members",
    label="Membres des groupes",
    group="Communauté",
    validate=s.validate_membership,
    fields=["id", "entity_id", "group_id", "member_id", "role", "joined_on", "left_on"],
    writable=["group_id", "member_id", "role", "joined_on", "left_on"],
)
res(
    model=SacramentRecord,
    endpoint=f"{M}/registers",
    label="Registres",
    group="Vie spirituelle",
    validate=s.validate_sacrament,
    fields=[
        "id",
        "entity_id",
        "number",
        "type_id",
        "member_id",
        "spouse_id",
        "date",
        "place",
        "officiant",
        "witnesses",
        "notes",
    ],
    writable=["type_id", "member_id", "spouse_id", "date", "place", "officiant", "witnesses", "notes"],
    filters={"number"},
    ordering="-date",
    actions={"certificate": s.certificate},
)
res(
    model=Service,
    endpoint=f"{M}/services",
    label="Cultes et réunions",
    group="Vie spirituelle",
    fields=[
        "id",
        "entity_id",
        "type_id",
        "date",
        "theme",
        "preacher",
        "men",
        "women",
        "children",
        "visitors",
        "collected",
    ],
    writable=["type_id", "date", "theme", "preacher", "men", "women", "children", "visitors"],
    ordering="-date",
    actions={"roll_call": s.mark_attendance},
    extra={"headcount": lambda o: o.headcount},
)
res(
    model=Attendance,
    endpoint=f"{M}/attendance",
    label="Présences",
    group="Vie spirituelle",
    fields=["id", "entity_id", "service_id", "member_id"],
    writable=["service_id", "member_id"],
)
res(
    model=Contribution,
    endpoint=f"{M}/gifts",
    label="Dîmes et offrandes",
    group="Finances",
    workflow=gift_flow,
    validate=s.validate_gift,
    fields=[
        "id",
        "entity_id",
        "number",
        "member_id",
        "fund_id",
        "service_id",
        "pledge_id",
        "date",
        "amount",
        "currency",
        "method",
        "reference",
        "status",
        "status_reason",
    ],
    writable=["member_id", "fund_id", "service_id", "pledge_id", "campaign_id", "date", "amount", "currency", "method",
              "reference"],
    filters={"number", "method"},
    ordering="-date",
)
res(
    model=Pledge,
    endpoint=f"{M}/pledges",
    label="Engagements",
    group="Finances",
    fields=["id", "entity_id", "member_id", "fund_id", "amount", "start", "end", "paid"],
    writable=["member_id", "fund_id", "amount", "start", "end"],
    ordering="end",
    actions={"progress": s.pledge_progress},
)
res(
    model=PastoralVisit,
    endpoint=f"{M}/visits",
    label="Visites pastorales",
    group="Pastorale",
    fields=["id", "entity_id", "member_id", "date", "visitor_id", "reason", "notes", "follow_up"],
    writable=["member_id", "date", "visitor_id", "reason", "notes", "follow_up"],
    ordering="-date",
)
res(
    model=PrayerRequest,
    endpoint=f"{M}/prayers",
    label="Sujets de prière",
    group="Pastorale",
    workflow=prayer_flow,
    validate=s.validate_prayer,
    fields=["id", "entity_id", "member_id", "requester", "subject", "confidential", "date", "testimony", "status"],
    writable=["member_id", "requester", "subject", "confidential", "date", "testimony"],
    ordering="-date",
)

B = ["id", "entity_id"]
res(model=Intercession, endpoint=f"{M}/intercessions", label="Intercesseurs", fields=B + ["prayer_id",
    "intercessor_id", "since"], writable=["prayer_id", "intercessor_id", "since"])
res(model=IntegrationPath, endpoint=f"{M}/paths", label="Parcours d'intégration", fields=REF + ["is_default"],
    writable=REFW + ["is_default"], ordering="order")
res(model=IntegrationStep, endpoint=f"{M}/path-steps", label="Étapes des parcours",
    fields=B + ["path_id", "order", "name", "days_after"], writable=["path_id", "order", "name", "days_after"],
    ordering="order")
res(model=Enrollment, endpoint=f"{M}/enrollments", label="Intégration des nouveaux", group="Communauté",
    workflow=enrollment_flow, validate=s.validate_enrollment,
    fields=B + ["member_id", "path_id", "started_on", "mentor_id", "status", "status_reason"],
    writable=["member_id", "path_id", "started_on", "mentor_id"], ordering="-started_on")
res(model=StepProgress, endpoint=f"{M}/step-progress", label="Avancement des étapes",
    fields=B + ["enrollment_id", "step_id", "due_on", "done_on", "notes"], writable=["notes"],
    actions={"complete": s.complete_step})
res(model=FollowUp, endpoint=f"{M}/follow-ups", label="Suivi des contacts", group="Communauté",
    fields=B + ["member_id", "date", "channel", "by_id", "notes", "next_on"],
    writable=["member_id", "date", "channel", "by_id", "notes", "next_on"], ordering="-date")
res(model=CellReport, endpoint=f"{M}/cell-reports", label="Rapports de cellules", group="Communauté",
    validate=s.validate_cell_report,
    fields=B + ["group_id", "date", "topic", "present", "guests", "decisions", "offering", "notes"],
    writable=["group_id", "date", "topic", "present", "guests", "decisions", "offering", "notes"], ordering="-date")
res(model=Oikos, endpoint=f"{M}/oikos", label="Cercle à évangéliser (oikos)",
    fields=B + ["member_id", "name", "phone", "relationship", "stage"],
    writable=["member_id", "name", "phone", "relationship", "stage"])
res(model=ServiceItem, endpoint=f"{M}/service-items", label="Déroulé du culte",
    fields=B + ["service_id", "order", "kind", "title", "leader", "minutes"],
    writable=["service_id", "order", "kind", "title", "leader", "minutes"], ordering="order")
res(model=Sermon, endpoint=f"{M}/sermons", label="Prédications", group="Vie spirituelle",
    fields=B + ["service_id", "date", "preacher", "title", "series", "scripture", "summary", "media_url"],
    writable=["service_id", "date", "preacher", "title", "series", "scripture", "summary", "media_url"],
    filters={"series"}, ordering="-date")
res(model=Appointment, endpoint=f"{M}/appointments", label="Rendez-vous pastoraux", group="Pastorale",
    workflow=appointment_flow, validate=s.validate_appointment,
    fields=B + ["pastor_id", "member_id", "starts_at", "minutes", "place", "reason", "status"],
    writable=["pastor_id", "member_id", "starts_at", "minutes", "place", "reason"], ordering="starts_at",
    calendar="starts_at")
res(model=CounselingNote, endpoint=f"{M}/counseling", label="Notes d'accompagnement", group="Pastorale",
    fields=B + ["member_id", "appointment_id", "date", "notes"], writable=["member_id", "appointment_id", "date",
                                                                          "notes"], ordering="-date")
res(model=Campaign, endpoint=f"{M}/campaigns", label="Campagnes de collecte", group="Finances",
    workflow=campaign_flow, validate=s.validate_campaign,
    fields=B + ["code", "name", "fund_id", "goal", "start", "end", "raised", "status"],
    writable=["code", "name", "fund_id", "goal", "start", "end"], ordering="-start",
    actions={"progress": s.campaign_progress})
res(model=ChurchTransfer, endpoint=f"{M}/church-transfers", label="Transferts entre églises", group="Communauté",
    fields=B + ["member_id", "to_entity_id", "to_member_ref", "date", "letter"], writable=[], ordering="-date")
res(model=Testimony, endpoint=f"{M}/testimonies", label="Témoignages", group="Vie spirituelle",
    workflow=testimony_flow, validate=s.validate_testimony,
    fields=B + ["member_id", "author", "title", "text", "date", "status", "status_reason"],
    writable=["member_id", "author", "title", "text", "date"], ordering="-date")

urlpatterns = [u for r in R for u in r.urls()]

from omni.vertical import side_menu  # noqa: E402

from . import dashboard  # noqa: E402,F401

side_menu(M, "members", "services", "gifts", "prayers", create="members", counts={"prayers": "status=open"})
