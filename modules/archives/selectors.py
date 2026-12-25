"""Reads of the archives: configuration checklist, visibility, search, disposal, allowed actions."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from django.db.models import Prefetch, Q, QuerySet
from django.utils import timezone

from omni.core.permissions import filter_queryset, has_perm

from . import permissions as perms
from .files import SCANNERS
from .models import Document, DocumentVersion, FilingNode
from .storage import LocalProvider, StorageError


# ── A02 configuration checklist ("requis configuré", catalogue § 9) ───────────────────────
@dataclass(frozen=True)
class Checklist:
    filing_plan: bool
    retention_rules: bool
    storage_space: bool
    antivirus: bool | None = None   # None: no antivirus add-on installed (item not shown)
    storage_provider: str = "local"
    storage_error: str = ""

    @property
    def complete(self) -> bool:
        return self.filing_plan and self.retention_rules and self.storage_space and self.antivirus is not False

    def as_dict(self) -> dict:
        return {"filing_plan": self.filing_plan, "retention_rules": self.retention_rules,
                "storage_space": self.storage_space, "antivirus": self.antivirus,
                "storage_provider": self.storage_provider, "storage_error": self.storage_error,
                "complete": self.complete}


def _storage_state(entity_id: int, check_storage: bool) -> tuple[bool, str, str]:
    """Remote providers: result of the last connection test (no network call per page view).
    Local disk: tested live (cheap)."""
    from .models import StorageConfig
    config = StorageConfig.objects.filter(entity_id=entity_id, is_active=True).first()
    if config is not None:
        return bool(config.last_check_ok), config.provider, config.last_error
    if not check_storage:
        return True, LocalProvider.name, ""
    try:
        LocalProvider().check()
        return True, LocalProvider.name, ""
    except (OSError, StorageError) as e:
        return False, LocalProvider.name, str(e)[:200]


def checklist(entity_id: int, *, check_storage: bool = True) -> Checklist:
    nodes = FilingNode.objects.filter(entity_id=entity_id, is_active=True)
    has_nodes = nodes.exists()
    # The schedule is apart from the plan: it must hold at least one active rule, and each top heading
    # must reach one (its own or through inheritance it covers its branch). Sub-headings may have none.
    from .models import RetentionRule
    has_rules = RetentionRule.objects.filter(entity_id=entity_id, is_active=True).exists()
    rules_ok = has_nodes and has_rules
    storage_ok, provider, error = _storage_state(entity_id, check_storage)
    antivirus = all(s.ping() for s in SCANNERS) if SCANNERS else None
    return Checklist(filing_plan=has_nodes, retention_rules=rules_ok, storage_space=storage_ok,
                     antivirus=antivirus, storage_provider=provider, storage_error=error)


def is_configured(entity_id: int) -> bool:
    """Public interface for add-ons that require "archives configured"."""
    return checklist(entity_id).complete


# ── Documents ─────────────────────────────────────────────────────────────────────────────
def visible_documents(user) -> QuerySet[Document]:
    versions = Prefetch("versions", queryset=DocumentVersion.objects.select_related("uploaded_by"))
    qs = Document.objects.select_related("node__retention_rule", "node__parent__retention_rule", "retention_rule",
                                         "producer", "created_by", "folder", "doc_type").prefetch_related(versions)
    return filter_queryset(qs, user, perms.VIEW)


def filter_documents(qs: QuerySet[Document], params) -> QuerySet[Document]:
    if entity := params.get("entity"):
        qs = qs.filter(entity_id=entity)
    if node := params.get("node_id"):
        qs = qs.filter(node_id__in=node_and_descendants(node))
    if node := params.get("in_node"):  # tree view: documents directly in the heading, outside any folder
        qs = qs.filter(node_id=node, folder__isnull=True)
    if folder := params.get("folder_id"):
        qs = qs.filter(folder_id=folder)
    if producer := params.get("producer_id"):
        qs = qs.filter(producer_id=producer)
    if params.get("confidential") in ("true", "false"):
        qs = qs.filter(confidential=params["confidential"] == "true")
    if days := params.get("recent"):
        try:
            qs = qs.filter(updated_at__gte=timezone.now() - dt.timedelta(days=int(days)))
        except ValueError:
            pass
    if params.get("type_id"):
        qs = qs.filter(doc_type_id=params["type_id"])
    if status := params.get("status"):
        qs = qs.filter(status__in=status.split(","))
    if params.get("due") == "true":  # A08: eligible for the final action
        qs = qs.filter(status=Document.Status.CLOSED, disposal_due_on__lte=timezone.localdate())
    if params.get("source_type") and params.get("source_id"):
        qs = qs.filter(source_type=params["source_type"], source_id=params["source_id"])
    if q := (params.get("q") or "").strip():
        qs = qs.filter(Q(title__icontains=q) | Q(node__code__icontains=q) | Q(node__title__icontains=q)
                       | Q(source_label__icontains=q))
    ordering = params.get("ordering") or "-created_at"
    allowed = {"updated_at", "-updated_at", "created_at", "-created_at", "title", "-title", "document_date", "-document_date",
               "disposal_due_on", "-disposal_due_on"}
    return qs.order_by(*[o for o in ordering.split(",") if o in allowed] or ["-created_at"])


def can_see_confidential(user, document: Document) -> bool:
    return not document.confidential or has_perm(user, perms.VIEW_CONFIDENTIAL, entity_id=document.entity_id)


def disposal_allowed(document: Document, action: str) -> bool:
    """Closed, due date reached, and the heading's final action permits it."""
    due = document.disposal_due_on is not None and document.disposal_due_on <= timezone.localdate()
    rule = document.retention_rule or document.node.effective_rule
    final = rule.final_action if rule else ""
    ok_rule = final in (action, FilingNode.FinalAction.REVIEW)
    return document.status == Document.Status.CLOSED and due and ok_rule


def allowed_actions(user, document: Document, cache: dict | None = None) -> list[str]:
    cache = {} if cache is None else cache

    def can(p: str) -> bool:
        key = (p, document.entity_id)
        if key not in cache:
            cache[key] = has_perm(user, p, entity_id=document.entity_id)
        return cache[key]

    active = document.status == Document.Status.ACTIVE
    visible_content = can_see_confidential(user, document)
    rules = {
        "download": document.status != Document.Status.DESTROYED and visible_content,
        "update": active and can(perms.CHANGE),
        "add_version": active and can(perms.CHANGE),
        "close": active and can(perms.CHANGE),
        "destroy": disposal_allowed(document, FilingNode.FinalAction.DESTROY) and can(perms.DISPOSE),
        "keep": disposal_allowed(document, FilingNode.FinalAction.KEEP) and can(perms.DISPOSE),
    }
    return [a for a, ok in rules.items() if ok]


def actor_unit_id(user, entity_id: int) -> int | None:
    """The unit of the user's current assignment in the entity (default producer)."""
    from omni.core.models import Assignment
    if not getattr(user, "pk", None):
        return None
    today = timezone.localdate()
    a = (Assignment.objects.filter(user=user, position__unit__entity_id=entity_id, starts_on__lte=today)
         .filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today)).order_by("kind", "starts_on")
         .values_list("position__unit_id", flat=True).first())
    return a


def node_and_descendants(node_id) -> list[int]:
    """The heading and every heading below it."""
    ids, frontier = [int(node_id)], [int(node_id)]
    while frontier:
        frontier = list(FilingNode.objects.filter(parent_id__in=frontier).values_list("pk", flat=True))
        ids += frontier
    return ids
