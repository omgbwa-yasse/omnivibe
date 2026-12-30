"""API of module 147: the office (/office/…: home, editors, files) and the generic lists (/apps/office).

Whatever the entrance, a person only reaches the documents they own or that are shared with them (RG01)."""
from __future__ import annotations

import base64
import functools
import json
import mimetypes
import time
from dataclasses import dataclass

from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils.http import content_disposition_header
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt

from omni.core.permissions import PermissionDenied, accessible_entities, ensure_perm, entity_members, has_perm
from omni.vertical import VResource, _body, _error, require, side_menu

from . import (
    dashboard,  # noqa: F401  (indicators)
    i18n,  # noqa: F401  (French labels)
    kinds,
    workflows,  # noqa: F401  (events)
)
from . import richtext as rt
from . import services as s
from .models import RANK, Comment, Document, Folder, PersonalMark, Share, ShareLink, Template, Version

M = "office"
BASE = ["id", "entity_id"]
R = []


# ── Generic lists ─────────────────────────────────────────────────────────────────────────────
@dataclass(kw_only=True)
class OfficeResource(VResource):
    """`limit(qs, user)` keeps the rows of the documents the user may open; actions follow the same limit."""
    limit: object = None

    def queryset(self, request):
        qs = super().queryset(request)
        return self.limit(qs, request.user) if self.limit else qs

    def action_view(self, request, pk: int, action: str):
        from omni.api import _auth
        if denied := _auth(request):
            return denied
        if not self.queryset(request).filter(pk=pk).exists():
            return JsonResponse({"message": "Not found"}, status=404)
        return super().action_view(request, pk, action)


def res(model, slug, label, group, fields, writable=(), limit=None, **kw):
    R.append(OfficeResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                            fields=[*BASE, *fields], writable=list(writable), limit=limit, **kw))


def _docs(qs, user):
    return qs.filter(pk__in=s.visible_documents(user).values("pk"), trashed_at__isnull=True)


def _of_docs(qs, user):
    return qs.filter(document__in=s.visible_documents(user))


def _shares(qs, user):
    return qs.filter(Q(document__owner=user) | Q(folder__owner=user) | Q(user=user))


def _restore(v, actor, data):
    return s.restore_version(v.document, actor, {"number": v.number})


DOCS, SHARING, REFS = "Documents", "Partage", "Référentiels"

res(Document, "documents", "Documents", DOCS,
    ["name", "kind", "folder_id", "owner_id", "description", "tags", "size", "edited_at", "edited_by_id"],
    ["name", "folder_id", "description", "tags"], limit=_docs, before_save=s.document_rules, ordering="-edited_at",
    filters={"kind", "folder_id", "owner_id"},
    actions={"duplicate": s.duplicate, "trash": s.trash, "take_out": s.take_out, "star": s.star,
             "read_text": s.read_text, "write_markdown": s.write_markdown, "make_link": s.make_link},
    action_perms=("share_document", "transfer_document"))
res(Folder, "folders", "Dossiers", DOCS, ["name", "parent_id", "owner_id", "color"], ["name", "parent_id", "color"],
    limit=lambda qs, u: qs.filter(pk__in=s.visible_folders(u).values("pk")), before_save=s.folder_rules,
    ordering="name", filters={"parent_id", "owner_id"}, actions={"remove": s.remove_folder})
res(Version, "versions", "Versions", DOCS, ["document_id", "number", "reason", "label", "created_by_id", "created_at"],
    [], limit=_of_docs, ordering="-id", filters={"document_id", "reason"}, actions={"bring_back": _restore})
res(Comment, "comments", "Commentaires", DOCS,
    ["document_id", "parent_id", "author_id", "body", "quote", "is_suggestion", "replacement", "status",
     "closed_by_id", "created_at"], ["document_id", "parent_id", "body", "quote", "is_suggestion", "replacement"],
    limit=_of_docs, before_save=s.comment_rules, ordering="-id", filters={"document_id", "status", "author_id"},
    actions={"close": s.close_comment})
res(Share, "shares", "Partages", SHARING, ["document_id", "folder_id", "user_id", "unit_id", "everyone", "level",
                                           "until"],
    ["document_id", "folder_id", "user_id", "unit_id", "everyone", "level", "until"], limit=_shares,
    before_save=s.share_rules, ordering="-id", filters={"document_id", "folder_id", "user_id", "unit_id", "level"},
    actions={"unshare": s.unshare})
res(ShareLink, "links", "Liens de partage", SHARING,
    ["document_id", "level", "can_download", "expires_at", "revoked_at", "uses"], [],
    limit=lambda qs, u: qs.filter(document__owner=u), ordering="-id", filters={"document_id"},
    actions={"revoke": s.revoke_link})
res(Template, "templates", "Modèles de documents", REFS,
    ["code", "name", "kind", "description", "order", "is_active"],
    ["code", "name", "kind", "description", "order", "is_active"], ordering="order", filters={"kind"})


# ── Office screens ────────────────────────────────────────────────────────────────────────────
def api(*methods: str, public: bool = False):
    def wrap(fn):
        @functools.wraps(fn)
        def view(request, *args, **kw):
            from omni.api import _auth
            if request.method not in methods:
                return JsonResponse({"message": "Method not allowed"}, status=405)
            if public and not request.headers.get("Authorization"):
                request.user = AnonymousUser()
            elif denied := _auth(request):
                return denied
            try:
                out = fn(request, *args, **kw)
            except (PermissionDenied, ValidationError) as e:
                return _error(e)
            return out if isinstance(out, HttpResponse) else JsonResponse(out, json_dumps_params={"default": str})
        return csrf_exempt(view)
    return wrap


def _entity(request) -> int:
    raw = request.GET.get("entity") or request.headers.get("X-Omni-Entity") or ""
    allowed = accessible_entities(request.user)
    e = allowed.filter(pk=int(raw)).first() if raw.isdigit() else allowed.order_by("id").first()
    if e is None or not has_perm(request.user, f"{M}.view_document", entity_id=e.pk):
        raise PermissionDenied(f"{M}.view_document")
    return e.pk


def person(u) -> dict | None:
    return {"id": u.pk, "name": u.get_full_name() or u.get_username(), "username": u.get_username()} if u else None


def _doc(request, pk: int, level: str = "view", light: bool = False) -> Document:
    """The document, once the right is checked; `light` leaves the content in the database (repeated exchanges)."""
    qs = Document.objects.select_related("folder")
    d = get_object_or_404(qs.defer("content", "text") if light else qs, pk=pk)
    s.need(d, request.user, level)
    return d


def card(d: Document, user, marks: dict | None = None) -> dict:
    mark = (marks or {}).get(d.pk)
    return {"id": d.pk, "name": d.name, "kind": d.kind, "folder_id": d.folder_id, "owner": person(d.owner),
            "mine": d.owner_id == user.pk, "tags": d.tags, "color": d.color, "size": d.size, "mime": d.mime,
            "filename": d.filename, "edited_at": d.edited_at, "edited_by": person(d.edited_by),
            "trashed_at": d.trashed_at, "excerpt": d.text[:180], "starred": bool(mark and mark.starred),
            "opened_at": mark.opened_at if mark else None, "pinned": bool(mark and mark.pinned),
            "away": bool(mark and mark.put_away_at), "remind_at": mark.remind_at if mark else None,
            "repeat": mark.repeat if mark else "", "shared": getattr(d, "shared", 0) > 0}


def folder_card(f: Folder, user) -> dict:
    return {"id": f.pk, "name": f.name, "parent_id": f.parent_id, "color": f.color, "mine": f.owner_id == user.pk,
            "owner": person(f.owner)}


@api("GET")
def home(request):
    """F01: the lists of the office (view = files, shared, recent, starred, trash; q = search everywhere)."""
    from django.db.models import Count
    eid, user = _entity(request), request.user
    view, q = request.GET.get("view") or "files", (request.GET.get("q") or "").strip()
    docs = s.visible_documents(user).filter(entity_id=eid)
    folders = Folder.objects.none()
    here, trail = None, []
    if raw := request.GET.get("folder"):
        here = get_object_or_404(s.visible_folders(user), pk=raw, entity_id=eid)
        reach, p = set(s.visible_folders(user).values_list("pk", flat=True)), here
        while p is not None and p.pk in reach:
            trail.insert(0, folder_card(p, user))
            p = p.parent
    if view == "trash":
        docs = docs.filter(owner=user, trashed_at__isnull=False).order_by("-trashed_at")
    else:
        docs = docs.filter(trashed_at__isnull=True)
        if q:
            docs = docs.filter(Q(name__icontains=q) | Q(text__icontains=q) | Q(description__icontains=q)
                               | Q(tags__icontains=json.dumps(q)[1:-1])).order_by("-edited_at")
            folders = s.visible_folders(user).filter(entity_id=eid, name__icontains=q)
        elif here:
            docs, folders = docs.filter(folder=here).order_by("name"), here.children.all()
        elif view == "shared":
            roots = s._to_me(user).filter(folder__isnull=False).values("folder_id")
            docs = docs.exclude(owner=user).filter(pk__in=s._to_me(user).filter(document__isnull=False)
                                                   .values("document_id")).order_by("-edited_at")
            folders = Folder.objects.filter(pk__in=roots, entity_id=eid).exclude(owner=user)
        elif view == "notes":
            docs = docs.filter(kind="note", source="")
            mine = PersonalMark.objects.filter(user=user)
            box = request.GET.get("box")
            if box == "away":
                docs = docs.filter(pk__in=mine.filter(put_away_at__isnull=False).values("document_id"))
            elif box == "reminders":
                docs = docs.filter(pk__in=mine.filter(remind_at__isnull=False).values("document_id"))
            else:
                docs = docs.exclude(pk__in=mine.filter(put_away_at__isnull=False).values("document_id"))
            docs = docs.order_by(Exists(mine.filter(document=OuterRef("pk"), pinned=True)).desc(), "-edited_at")
        elif view == "recent":
            docs = docs.filter(marks__user=user, marks__opened_at__isnull=False).order_by("-marks__opened_at")
        elif view == "starred":
            docs = docs.filter(marks__user=user, marks__starred=True).order_by("name")
        else:
            docs = docs.filter(owner=user, folder__isnull=True).order_by("name")
            folders = Folder.objects.filter(owner=user, entity_id=eid, parent__isnull=True)
    if kind := request.GET.get("kind"):
        docs = docs.filter(kind=kind)
    if tag := request.GET.get("tag"):
        docs = docs.filter(tags__icontains=json.dumps(tag))
    total = docs.count()
    board = view == "notes"
    rows = list((docs if board else docs.defer("content")).select_related("owner", "edited_by")
                .annotate(shared=Count("shares", distinct=True))[:300])
    marks = {m.document_id: m for m in PersonalMark.objects.filter(user=user, document__in=rows)}
    on = kinds.enabled(eid)
    names, found = s.extras([d.pk for d in rows], user, eid)
    return {
        "view": view, "total": total, "extras": names,
        "documents": [card(d, user, marks) | {"extras": found.get(d.pk, {})}
                      | (rt.preview(d.content) if board and d.kind == "note" else {})
                      for d in rows],
        "folders": [folder_card(f, user) for f in folders.select_related("owner").order_by("name")[:300]],
        "folder": folder_card(here, user) if here else None, "trail": trail,
        "can_add": has_perm(user, f"{M}.add_document", entity_id=eid)
        and (here is None or s.folder_rank(here, user) >= RANK["edit"]),
        "used": s.used_bytes(user, eid), "quota": s.setting("quota_mb", eid) * 1024 * 1024,
        "max_file": s.setting("max_file_mb", eid) * 1024 * 1024, "trash_days": s.setting("trash_days", eid),
        "can_link": s.may_link(user, eid),
        "can_transfer": has_perm(user, f"{M}.transfer_document", entity_id=eid),
        "kinds": [{"code": k.code, "label": k.label, "label_en": k.label_en,
                   "imports": [f.ext for f in k.formats if f.load]} for k in on.values()],
        "templates": list(Template.objects.filter(entity_id=eid, is_active=True, archived_at__isnull=True,
                                                  kind__in=list(on)).order_by("order", "name")
                          .values("id", "name", "kind", "description")),
    }


@api("GET")
def tree(request):
    """Folders where the person may put a document (choice of a destination)."""
    eid = _entity(request)
    return {"folders": [folder_card(f, request.user) for f in
                        Folder.objects.filter(owner=request.user, entity_id=eid).order_by("name")]}


def _folder(request, raw, eid: int) -> Folder | None:
    return get_object_or_404(s.visible_folders(request.user), pk=raw, entity_id=eid) if raw else None


@api("POST")
def new(request):
    eid, data = _entity(request), _body(request)
    template = None
    if data.get("template_id"):
        template = get_object_or_404(Template, pk=data["template_id"], entity_id=eid, is_active=True)
    d = s.create(actor=request.user, entity_id=eid, name=str(data.get("name") or (template.name if template else "")),
                 kind=template.kind if template else str(data.get("kind") or ""), template=template,
                 folder=_folder(request, data.get("folder_id"), eid), content=data.get("content"),
                 tags=data.get("tags"), color=str(data.get("color") or ""))
    require(d.kind != "file", "RG06", _("Choose the type of the document."), "kind")
    return card(d, request.user)


@api("POST")
def labels(request):
    """Renames or removes a label everywhere."""
    data = _body(request)
    return {"documents": s.relabel(request.user, _entity(request), str(data.get("old") or ""),
                                   str(data.get("new") or ""))}


@api("POST")
def upload(request):
    eid = _entity(request)
    f = request.FILES.get("file")
    require(f is not None, "RG04", _("Choose a file."), "file")
    d = s.receive(actor=request.user, entity_id=eid, file=f, folder=_folder(request, request.POST.get("folder"), eid),
                  convert=request.POST.get("convert") != "false")
    return card(d, request.user)


@api("GET")
def people(request):
    eid = _entity(request)
    q = (request.GET.get("q") or "").strip()
    users = entity_members(eid)
    if q:
        users = users.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q))
    from omni.core.models import Unit
    units = Unit.objects.filter(entity_id=eid, is_active=True, name__icontains=q)
    return {"people": [person(u) for u in users[:12]], "units": list(units.values("id", "name")[:6])}


def detail(d: Document, user, r: int) -> dict:
    from omni.core.permissions import permissions_in
    kind = kinds.enabled(d.entity_id).get(d.kind)
    ext = s.extension(d.filename)
    writes = bool(permissions_in(user, d.entity_id, [f"{M}.change_document"]))
    level = s.LEVEL[r]
    names, found = s.extras([d.pk], user, d.entity_id)
    return {**card(d, user, {d.pk: PersonalMark.objects.filter(document=d, user=user).first()}),
            "offers": names, "extras": found.get(d.pk, {}),
            "description": d.description, "entity_id": d.entity_id, "source": d.source,
            "origin": src.origin(d) if (src := s.source_of(d)) and src.origin else None,
            "can_publish": bool(src and src.publish and r >= RANK["edit"]),
            "trail": [folder_card(f, user) for f in _trail(d, user)],
            "level": level if writes or r <= RANK["comment"] else "comment",
            "can_share": r == RANK["owner"] and not d.source and has_perm(user, f"{M}.share_document",
                                                                           entity_id=d.entity_id),
            "links_enabled": s.may_link(user, d.entity_id),
            "link_max_days": s.setting("link_max_days", d.entity_id),
            "editor": bool(kind), "original": bool(d.storage_ref),
            "openable": d.kind == "file" and bool(d.storage_ref) and bool(kinds.for_extension(ext, d.entity_id)),
            "exports": [f.ext for f in kind.formats if f.dump] if kind else [],
            "content": d.content if kind else None, "text": "" if kind else d.text[:20000],
            "epoch": d.epoch, "seeded": d.seeded}


def _trail(d: Document, user) -> list[Folder]:
    reach, out, p = set(s.visible_folders(user).values_list("pk", flat=True)), [], d.folder
    while p is not None and p.pk in reach:
        out.insert(0, p)
        p = p.parent
    return out


@api("GET", "PATCH", "DELETE")
def doc(request, pk: int):
    if request.method == "GET":
        d = _doc(request, pk)
        s.mark(d, request.user, opened=True)
        return detail(d, request.user, s.rank(d, request.user))
    d = _doc(request, pk, "edit")
    if request.method == "DELETE":
        s.purge(d, request.user)
        return {"removed": True}
    data = _body(request)
    d.updated_by = request.user
    for name in ("name", "description", "tags", "color"):
        if name in data:
            setattr(d, name, data[name])
    if "folder_id" in data:
        d.folder = _folder(request, data["folder_id"], d.entity_id)
    d.name = str(d.name).strip()[:190] or _("Untitled")
    d.full_clean(exclude=["entity", "owner"])
    s.document_rules(d, False)
    d.save(update_fields=["name", "description", "tags", "color", "folder", "updated_by", "updated_at"])
    return card(d, request.user)


@api("POST")
def act(request, pk: int, action: str):
    d = _doc(request, pk)
    data, user = _body(request), request.user
    if action == "star":
        return s.star(d, user, data)
    if action == "duplicate":
        return card(s.duplicate(d, user, data), user)
    if action == "fill":
        return card(s.fill(d, user, data.get("content")), user)
    if action == "keep":
        return card(d, user, {d.pk: s.keep(d, user, data)})
    if action in ("trash", "take-out"):
        return card((s.trash if action == "trash" else s.take_out)(d, user), user)
    if action == "open":
        return card(s.open_in_editor(d, user), user)
    if action == "publish":
        return card(s.publish(d, user), user)
    if action == "link":
        return s.make_link(d, user, data)
    return JsonResponse({"message": f"Unknown action: {action}"}, status=404)


# ── Live edition ──────────────────────────────────────────────────────────────────────────────
PRESENCE_SECONDS = 20


def _b64(raw) -> bytes:
    try:
        return base64.b64decode(raw or "", validate=True)
    except (ValueError, TypeError):
        require(False, "RG06", _("Unreadable change."))
        raise AssertionError from None


def _presence(d: Document, user, client: str, state, leave: bool) -> list[dict]:
    """People on the document, kept in the cache only: nothing is written about who looks at what."""
    key, now = f"office:live:{d.pk}", time.time()
    people = {c: p for c, p in (cache.get(key) or {}).items() if now - p["at"] < PRESENCE_SECONDS}
    if leave:
        people.pop(client, None)
    elif client:
        people[client] = {"user": person(user), "state": str(state or "")[:4000], "at": now}
    cache.set(key, people, PRESENCE_SECONDS * 3)
    return [{"client": c, **p["user"], "state": p["state"]} for c, p in people.items() if c != client]


@api("POST")
def sync(request, pk: int):
    """RG12: send my changes, receive those of the others and who is there."""
    data = _body(request)
    blobs = [_b64(x) for x in data.get("updates") or []]
    d = _doc(request, pk, "edit" if blobs else "view", light=True)
    client = str(data.get("client") or "")[:40]
    if blobs and s.push(d, request.user, epoch=s._int(data.get("epoch")), client=client, blobs=blobs):
        d.refresh_from_db(fields=["seq", "epoch", "seeded"])
        accepted = True
    else:
        accepted = not blobs
    since = s._int(data.get("since")) if s._int(data.get("epoch")) == d.epoch else 0
    # Updates below the merged state were folded into it: a late client receives the merged state (Yjs merges twice
    # the same change without harm).
    updates = s.pull(d, since) if d.seeded else []
    return {"epoch": d.epoch, "seeded": d.seeded, "accepted": accepted,
            "seq": updates[-1][0] if updates else max(since, 0), "last": d.seq, "saved": d.saved_seq,
            "updates": [[n, base64.b64encode(b).decode()] for n, b in updates],
            "peers": _presence(d, request.user, client, data.get("presence"), bool(data.get("leave"))),
            "comments": d.comments.order_by("-updated_at").values_list("updated_at", flat=True).first(),
            "name": d.name}


@api("POST")
def seed(request, pk: int):
    data = _body(request)
    d = _doc(request, pk, "edit")
    done = s.seed_live(d, request.user, epoch=s._int(data.get("epoch")), client=str(data.get("client") or ""),
                       state=_b64(data.get("state")))
    return {"seeded": done}


@api("POST")
def snapshot(request, pk: int):
    data = _body(request)
    d = _doc(request, pk, "edit")
    return {"saved": s.save_live(d, request.user, epoch=s._int(data.get("epoch")), upto=s._int(data.get("upto")),
                                 content=data.get("content"), state=_b64(data.get("state")))}


# ── Versions, comments, sharing ───────────────────────────────────────────────────────────────
def version_card(v: Version) -> dict:
    return {"id": v.pk, "number": v.number, "reason": v.reason, "label": v.label, "at": v.created_at,
            "by": person(v.created_by)}


@api("GET", "POST")
def versions(request, pk: int):
    if request.method == "POST":
        return version_card(s.name_version(_doc(request, pk, "edit"), request.user, _body(request)))
    d = _doc(request, pk)
    return {"versions": [version_card(v) for v in d.versions.select_related("created_by").defer("content", "text")]}


@api("GET", "POST")
def version(request, pk: int, number: int):
    if request.method == "POST":
        d = s.restore_version(_doc(request, pk, "edit"), request.user, {"number": number})
        return {"epoch": d.epoch}
    d = _doc(request, pk)
    v = get_object_or_404(Version, document=d, number=number)
    other = request.GET.get("with")
    after = d.text if other in (None, "", "current") else get_object_or_404(Version, document=d, number=other).text
    return {**version_card(v), "content": v.content, "changes": s.compare(v.text, after)}


def comment_card(c: Comment, user, r: int) -> dict:
    return {"id": c.pk, "parent_id": c.parent_id, "author": person(c.author), "body": c.body, "quote": c.quote,
            "anchor": c.anchor, "is_suggestion": c.is_suggestion, "replacement": c.replacement, "status": c.status,
            "closed_by": person(c.closed_by), "at": c.created_at, "mine": c.author_id == user.pk}


@api("GET", "POST")
def comments(request, pk: int):
    if request.method == "POST":
        d = _doc(request, pk, "comment")
        c = s.add_comment(d, request.user, _body(request))
        return comment_card(c, request.user, 0)
    d = _doc(request, pk)
    return {"comments": [comment_card(c, request.user, 0) for c in
                         d.comments.filter(archived_at__isnull=True).select_related("author", "closed_by")]}


@api("POST", "DELETE")
def comment(request, pk: int, cid: int):
    d = _doc(request, pk, "comment")
    c = get_object_or_404(Comment, pk=cid, document=d)
    if request.method == "DELETE":
        if c.author_id != request.user.pk and s.rank(d, request.user) < RANK["owner"]:
            raise PermissionDenied(f"{M}.change_comment")
        c.delete()
        return {"removed": True}
    return comment_card(s.close_comment(c, request.user, _body(request)), request.user, 0)


def share_card(x: Share) -> dict:
    return {"id": x.pk, "user": person(x.user), "unit": {"id": x.unit_id, "name": x.unit.name} if x.unit_id else None,
            "everyone": x.everyone, "level": x.level, "until": x.until, "inherited": False}


def _sharing(request, target, *, document=None, folder=None):
    owner_rank = s.rank(document, request.user) if document else s.folder_rank(folder, request.user)
    if request.method == "POST":
        data = _body(request)
        x = s.share(actor=request.user, document=document, folder=folder, user_id=data.get("user_id") or None,
                    unit_id=data.get("unit_id") or None, everyone=bool(data.get("everyone")),
                    level=str(data.get("level") or "view"), until=data.get("until") or None)
        return share_card(x)
    require(owner_rank > 0, "RG01", _("Not found"))
    rows = target.shares.select_related("user", "unit").filter(archived_at__isnull=True)
    out = [share_card(x) for x in rows]
    if owner_rank < RANK["owner"]:
        out = [x for x in out if x["user"] and x["user"]["id"] == request.user.pk]
    p = document.folder if document else folder.parent
    while p is not None and owner_rank == RANK["owner"]:
        out += [{**share_card(x), "inherited": True, "from": p.name} for x in p.shares.select_related("user", "unit")]
        p = p.parent
    links = [{"id": x.pk, "level": x.level, "expires_at": x.expires_at, "can_download": x.can_download, "uses": x.uses}
             for x in document.links.filter(revoked_at__isnull=True)] if document and owner_rank == 4 else []
    from django.utils import timezone
    return {"owner": person(target.owner), "shares": out,
            "links": [x for x in links if x["expires_at"] > timezone.now()], "can_manage": owner_rank == RANK["owner"]}


@api("GET", "POST")
def doc_shares(request, pk: int):
    d = _doc(request, pk)
    return _sharing(request, d, document=d)


@api("GET", "POST")
def folder_shares(request, pk: int):
    f = get_object_or_404(s.visible_folders(request.user), pk=pk)
    return _sharing(request, f, folder=f)


@api("DELETE")
def share_one(request, pk: int):
    x = get_object_or_404(Share.objects.select_related("document", "folder"), pk=pk)
    return s.unshare(x, request.user)


@api("DELETE")
def link_one(request, pk: int):
    s.revoke_link(get_object_or_404(ShareLink.objects.select_related("document"), pk=pk), request.user)
    return {"removed": True}


@api("POST", "PATCH", "DELETE")
def folder(request, pk: int = 0):
    data, user = _body(request), request.user
    if not pk:
        eid = _entity(request)
        if not has_perm(user, f"{M}.add_folder", entity_id=eid):
            raise PermissionDenied(f"{M}.add_folder")
        f = Folder(entity_id=eid, created_by=user, updated_by=user, name=str(data.get("name") or "").strip(),
                   parent=_folder(request, data.get("parent_id"), eid), color=str(data.get("color") or ""))
        f.full_clean(exclude=["entity", "owner"])
        s.folder_rules(f, True)
        f.save()
        return folder_card(f, user)
    f = get_object_or_404(s.visible_folders(user), pk=pk)
    if not has_perm(user, f"{M}.change_folder", entity_id=f.entity_id):
        raise PermissionDenied(f"{M}.change_folder")
    if request.method == "DELETE":
        return s.remove_folder(f, user)
    f.updated_by = user
    if "name" in data:
        f.name = str(data["name"]).strip()
    if "color" in data:
        f.color = data["color"]
    if "parent_id" in data:
        f.parent = _folder(request, data["parent_id"], f.entity_id)
    f.full_clean(exclude=["entity", "owner"])
    s.folder_rules(f, False)
    f.save()
    return folder_card(f, user)


# ── Files ─────────────────────────────────────────────────────────────────────────────────────
SAFE_INLINE = {"application/pdf", "image/png", "image/jpeg", "image/gif", "image/webp", "text/plain", "audio/mpeg",
               "video/mp4"}


def _send(data: bytes, mime: str, name: str, inline: bool) -> HttpResponse:
    """RG07: only harmless types are shown in the page, everything else is downloaded."""
    inline = inline and mime in SAFE_INLINE
    r = HttpResponse(data, content_type=mime if inline or mime not in ("text/html", "image/svg+xml")
                     else "application/octet-stream")
    r["Content-Disposition"] = content_disposition_header(not inline, name)
    r["X-Content-Type-Options"] = "nosniff"
    r["Cache-Control"] = "private, max-age=3600" if inline else "private, no-store"
    return r


@api("GET")
def original(request, pk: int):
    d = _doc(request, pk)
    return _send(s.original(d), d.mime, d.filename, request.GET.get("inline") == "1")


@api("GET")
def thumb(request, pk: int):
    """First page of the document; the address changes with the document, so the browser may keep the picture."""
    from . import convert
    data = convert.thumbnail(_doc(request, pk))
    return _send(data, "image/webp", "apercu.webp", True) if data else HttpResponse(status=404)


@api("GET")
def export(request, pk: int, ext: str):
    d = _doc(request, pk)
    data, mime = s.export(d, ext)
    return _send(data, mime, f"{d.name}.{ext}", False)


@api("POST")
def assets(request, pk: int):
    d = _doc(request, pk, "edit")
    f = request.FILES.get("file")
    require(f is not None, "RG04", _("Choose a file."), "file")
    s._room(d.owner, d.entity_id, f.size)
    a = s.add_asset(d, f.read(), f.content_type or "", f.name, request.user)
    return {"src": s.asset_src(a), "name": a.name}


@api("GET")
def asset(request, pk: int, aid: int):
    d = _doc(request, pk)
    a = get_object_or_404(d.assets, pk=aid)
    return _send(s._load(a.where, a.storage_ref, a.entity_id), a.mime, a.name or f"image-{a.pk}", True)


# ── Links ─────────────────────────────────────────────────────────────────────────────────────
def _link(request, token: str) -> ShareLink:
    link = s.find_link(token)
    if link is None:
        raise ValidationError({"link": [_("This link is no longer valid.")]})
    if not request.user.is_authenticated and not s.setting("anonymous_links", link.entity_id):
        raise ValidationError({"link": [_("Sign in to Omni to open this link.")]})
    return link


@api("GET", public=True)
def public(request, token: str):
    """RG11: read only without an account; a member of the entity is sent to the document with their right."""
    link = _link(request, token)
    d = link.document
    if request.user.is_authenticated and s.join_by_link(link, request.user):
        return {"document_id": d.pk}
    if not s.setting("anonymous_links", link.entity_id):
        raise ValidationError({"link": [_("Sign in to Omni to open this link.")]})
    from django.db.models import F
    ShareLink.objects.filter(pk=link.pk).update(uses=F("uses") + 1)
    kind = kinds.enabled(d.entity_id).get(d.kind)
    raw = json.dumps(d.content if kind else None).replace(f'"/office/files/{d.pk}/assets/',
                                                          f'"/office/s/{token}/assets/')
    return {"name": d.name, "kind": d.kind, "content": json.loads(raw), "text": "" if kind else d.text[:20000],
            "mime": d.mime, "size": d.size, "owner": d.owner.get_full_name() or d.owner.get_username(),
            "expires_at": link.expires_at, "can_download": link.can_download, "original": bool(d.storage_ref),
            "exports": [f.ext for f in kind.formats if f.dump] if kind and link.can_download else []}


@api("GET", public=True)
def public_asset(request, token: str, aid: int):
    a = get_object_or_404(_link(request, token).document.assets, pk=aid)
    return _send(s._load(a.where, a.storage_ref, a.entity_id), a.mime, a.name or "image", True)


@api("GET", public=True)
def public_file(request, token: str, ext: str):
    link = _link(request, token)
    d = link.document
    if ext == "preview":
        return _send(s.original(d), d.mime, d.filename, True)
    require(link.can_download, "RG11", _("Download is not allowed on this link."))
    if ext == "original":
        return _send(s.original(d), d.mime, d.filename, False)
    data, mime = s.export(d, ext)
    return _send(data, mime or mimetypes.guess_type(f"a.{ext}")[0], f"{d.name}.{ext}", False)


@api("GET", "POST")
def hand_over(request):
    """Who owns documents here (how many, never which), then the transfer; people who have left are listed too."""
    from django.contrib.auth import get_user_model
    from django.db.models import Count
    eid, data = _entity(request), _body(request)
    User = get_user_model()
    if request.method == "GET":
        ensure_perm(request.user, f"{M}.transfer_document", entity_id=eid)
        counts = dict(Document.objects.filter(entity_id=eid).values_list("owner").annotate(n=Count("pk")))
        return {"owners": [{**person(u), "documents": counts[u.pk]} for u in User.objects.filter(pk__in=counts)
                           .order_by("last_name", "first_name", "username")]}
    return s.hand_over(actor=request.user, entity_id=eid, giver=get_object_or_404(User, pk=s._int(data.get("from"))),
                       receiver=get_object_or_404(User, pk=s._int(data.get("to"))))


D = f"{M}/doc/<int:pk>"
urlpatterns = [
    path(f"{M}/home", home), path(f"{M}/tree", tree), path(f"{M}/new", new), path(f"{M}/labels", labels),
    path(f"{M}/upload", upload),
    path(f"{M}/people", people), path(f"{M}/hand-over", hand_over),
    path(f"{M}/folder", folder), path(f"{M}/folder/<int:pk>", folder),
    path(f"{M}/folder/<int:pk>/shares", folder_shares),
    path(f"{M}/share/<int:pk>", share_one), path(f"{M}/link/<int:pk>", link_one),
    path(D, doc), path(f"{D}/do/<slug:action>", act), path(f"{D}/sync", sync), path(f"{D}/seed", seed),
    path(f"{D}/snapshot", snapshot), path(f"{D}/versions", versions), path(f"{D}/versions/<int:number>", version),
    path(f"{D}/comments", comments), path(f"{D}/comments/<int:cid>", comment), path(f"{D}/shares", doc_shares),
    path(f"{D}/original", original), path(f"{D}/thumb", thumb), path(f"{D}/export/<slug:ext>", export),
    path(f"{D}/assets", assets),
    path(f"{D}/assets/<int:aid>", asset),
    path(f"{M}/public/<str:token>", public), path(f"{M}/public/<str:token>/assets/<int:aid>", public_asset),
    path(f"{M}/public/<str:token>/file/<slug:ext>", public_file),
] + [u for r in R for u in r.urls()]

# Side menu (docs/menu-lateral.md)
side_menu(M, "documents", "folders", "comments", counts={"comments": "status=open"})
