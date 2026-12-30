"""Screens and API of module 148 (docs/api.md): one resource per object, grouped as in the side menu."""
from omni.vertical import VResource, show_in_menu, side_menu

from . import (
    i18n,  # noqa: F401  (French labels)
)
from . import services as s
from .models import (
    Acceptance,
    Amendment,
    Appeal,
    Assessment,
    Bid,
    BidLot,
    Buyer,
    Competitor,
    Contract,
    Criterion,
    Guarantee,
    KeyPerson,
    LossReason,
    Lot,
    Notice,
    Partner,
    PastProject,
    Piece,
    PieceType,
    PriceLine,
    PublicHoliday,
    Question,
    RuleSet,
    ServiceOrder,
    Statement,
    VaultDocument,
    Watch,
)
from .workflows import (
    appeal_flow,
    bid_flow,
    contract_flow,
    guarantee_flow,
    notice_flow,
    piece_flow,
    statement_flow,
)

M = "public_tenders"
REF = ["code", "name", "order", "is_active"]
STATE = ["status", "status_reason"]
R: list[VResource] = []


def res(model, slug, label, group, writable, extra=(), **kw) -> None:
    kw.setdefault("filters", set())
    R.append(VResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                       fields=["id", "entity_id", *(["number"] if "number" in extra else []), *writable,
                               *(x for x in extra if x != "number")], writable=list(writable), **kw))


WATCH, FILES, VAULT, WORK, REFS = "Veille", "Réponses", "Coffre", "Marchés obtenus", "Référentiels"

# ── Veille ──
res(Notice, "notices", "Avis", WATCH,
    ["reference", "title", "buyer_id", "procedure", "category", "region", "funding", "published_on", "deadline",
     "opening_at", "place", "online", "url", "amount", "bid_bond", "file_price", "validity_days", "summary"],
    ("number", *STATE), workflow=notice_flow, before_save=s.notice_rules, ordering="deadline",
    numbering={"setting": "numbering.notice", "name": "notice"}, calendar="deadline",
    filters={"category", "procedure", "region"}, actions={"answer": s.answer},
    action_states={"answer": ("new", "followed", "answered")})
res(Lot, "lots", "Lots", WATCH, ["notice_id", "code", "title", "amount", "bid_bond"], before_save=s.lot_rules)
res(Buyer, "buyers", "Acheteurs", WATCH, ["name", "kind", "contact_id", "region", "website", "notes"],
    filters={"kind"}, ordering="name", actions={"import_notices": s.import_notices})
res(Watch, "watches", "Alertes", WATCH,
    ["name", "user_id", "keywords", "excluded", "category", "region", "min_amount", "is_active"],
    before_save=s.watch_rules, filters={"is_active"})

# ── Réponses ──
res(Bid, "bids", "Réponses", FILES,
    ["notice_id", "title", "manager_id", "rules_id", "all_lots", "strategy", "overhead_rate", "discount_rate",
     "tax_rate", "opened_on", "result_on", "loss_reason_id", "lessons"],
    ("number", "score", "total_cost", "total", "total_incl", "margin_rate", "margin_reason", "asked_by_id",
     "decided_by_id", "decided_at", "submitted_at", "receipt", *STATE),
    workflow=bid_flow, before_save=s.bid_rules, numbering={"setting": "numbering.bid", "name": "bid"},
    ordering="-id", action_perms=("decide_bid", "submit_bid"),
    actions={"check_file": s.check_file, "fill_file": s.fill_file, "import_prices": s.import_prices,
             "apply_margin": s.apply_margin,
             "build_package": s.build_package},
    action_states={"check_file": ("preparing", "ready"), "fill_file": ("preparing",),
                   "import_prices": ("study", "decision", "preparing"),
                   "apply_margin": ("study", "decision", "preparing"),
                   "build_package": ("preparing", "ready", "submitted")})
res(Assessment, "assessments", "Grille de décision", FILES, ["bid_id", "criterion_id", "score", "comment"],
    before_save=s.assessment_rules)
res(Piece, "pieces", "Pièces du dossier", FILES,
    ["bid_id", "section", "order", "title", "type_id", "mandatory", "assignee_id", "due_on", "vault_id", "notes"],
    ("status", "status_reason", "prepared_by_id"), workflow=piece_flow,
    before_save=s.piece_rules, filters={"section", "mandatory"}, ordering="due_on", calendar="due_on",
    action_perms=("check_piece",))
res(BidLot, "bid-lots", "Lots répondus", FILES, ["bid_id", "lot_id"], before_save=s.bidlot_rules)
res(PriceLine, "prices", "Bordereau des prix", FILES,
    ["bid_id", "lot_id", "code", "order", "label", "unit", "quantity", "unit_cost", "unit_price"],
    ("total", "total_cost"), before_save=s.price_rules, ordering="order")
res(Partner, "partners", "Groupement et sous-traitants", FILES,
    ["bid_id", "contact_id", "role", "joint", "share", "tasks", "agreement_on"], before_save=s.partner_rules)
res(Question, "questions", "Questions à l'acheteur", FILES,
    ["bid_id", "title", "asked_on", "answer", "answered_on"], before_save=s.question_rules)
res(Competitor, "competitors", "Ouverture des plis", FILES,
    ["bid_id", "name", "ours", "amount", "technical_score", "rank", "winner", "notes"],
    before_save=s.competitor_rules)
res(Appeal, "appeals", "Recours", FILES, ["bid_id", "stage", "title", "facts", "addressee", "decision"],
    ("limit_on", "sent_on", "late", *STATE), workflow=appeal_flow, before_save=s.appeal_rules, ordering="-id",
    filters={"stage"})

# ── Coffre ──
res(VaultDocument, "vault", "Documents du coffre", VAULT,
    ["title", "kind", "type_id", "issuer", "reference", "issued_on", "expires_on", "owner_id", "notes"],
    before_save=s.vault_rules, filters={"kind"}, ordering="expires_on", calendar="expires_on")
res(PastProject, "references", "Références", VAULT,
    ["title", "client", "category", "amount", "started_on", "ended_on", "role", "proof_id", "description"],
    filters={"category"}, ordering="-ended_on")
res(KeyPerson, "staff", "Personnel clé", VAULT, ["name", "job", "diploma", "years", "cv_id", "consent_on"],
    ordering="name")
res(Guarantee, "guarantees", "Cautions et garanties", VAULT,
    ["kind", "bid_id", "contract_id", "bank", "reference", "amount", "fees", "issued_on", "expires_on"],
    ("released_on", *STATE), workflow=guarantee_flow, before_save=s.guarantee_rules, ordering="expires_on",
    filters={"kind"}, calendar="expires_on")

# ── Marchés obtenus ──
res(Contract, "contracts", "Marchés", WORK,
    ["reference", "title", "buyer_id", "bid_id", "category", "manager_id", "rules_id", "amount", "signed_on",
     "notified_on", "duration_days", "warranty_months", "advance_rate", "retention_rate"],
    ("number", "current_amount", "start_on", "end_on", "provisional_on", "final_on", *STATE),
    workflow=contract_flow, before_save=s.contract_rules, ordering="-id",
    numbering={"setting": "numbering.contract", "name": "contract"}, filters={"category"}, calendar="end_on",
    actions={"estimate_penalties": s.estimate_penalties})
res(ServiceOrder, "service-orders", "Ordres de service", WORK,
    ["contract_id", "kind", "reference", "effective_on", "description"], before_save=s.order_rules)
res(Amendment, "amendments", "Avenants", WORK,
    ["contract_id", "title", "amount_change", "days_change", "signed_on"], before_save=s.amendment_rules)
res(Statement, "statements", "Décomptes", WORK,
    ["contract_id", "is_advance", "period_end", "gross", "penalties"],
    ("number", "retention", "advance_recovered", "net", "sent_on", "approved_on", "paid_on", *STATE),
    workflow=statement_flow, before_save=s.statement_rules, ordering="-id",
    numbering={"setting": "numbering.statement", "name": "statement"})
res(Acceptance, "acceptances", "Réceptions", WORK,
    ["contract_id", "kind", "held_on", "pronounced", "reserves", "reserves_until", "lifted_on"],
    before_save=s.acceptance_rules)

# ── Référentiels ──
res(PieceType, "piece-types", "Types de pièces", REFS,
    [*REF, "section", "category", "mandatory", "validity_months", "days_before", "description"], ordering="order",
    filters={"section"})
res(Criterion, "criteria", "Critères de décision", REFS, [*REF, "weight", "eliminatory", "description"],
    ordering="order")
res(LossReason, "loss-reasons", "Motifs de perte", REFS, REF, ordering="order")
RULES = [f.name for f in RuleSet._meta.fields if f.name not in {
    "id", "entity", "created_by", "updated_by", "created_at", "updated_at", "archived_at", "is_system", *REF}]
res(RuleSet, "rules", "Règles des pays", REFS, [*REF, *RULES], ordering="order")
res(PublicHoliday, "holidays", "Jours fériés", REFS, ["name", "date", "yearly"], ordering="date")

urlpatterns = [u for r in R for u in r.urls()]
show_in_menu(M, "pieces", "statements")
side_menu(M, "notices", "bids", "pieces", "contracts", create="notices", counts={"pieces": "status=todo"})
