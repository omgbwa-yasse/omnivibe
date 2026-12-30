"""Business rules of module 147 Office (docs/02-fonctionnalites.md, RG01–RG16).

Documents are personal: only their owner and the people they are shared with read them, administrators included
(RG01). The right of a person is the highest of: owner, share of the document, share of a folder above it (RG02).
"""
from __future__ import annotations

import calendar
import datetime as dt
import difflib
import hashlib
import io
import json
import mimetypes
import re
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _

from omni import storage
from omni.core.permissions import PermissionDenied, entity_members, has_perm
from omni.core.settings import get_setting
from omni.vertical import BusinessRuleError, emit, payload, require

from . import kinds
from .models import (
    RANK,
    Asset,
    Comment,
    Document,
    Folder,
    PersonalMark,
    Repeat,
    Share,
    ShareLink,
    Template,
    Update,
    Version,
)

M = "office"
P = "office."
LEVEL = {v: k for k, v in RANK.items()}
PICTURES = {"image/png", "image/jpeg", "image/gif", "image/webp"}


@dataclass(frozen=True)
class Source:
    """Application that owns documents opened here: it gives the rights, and may take the document back."""
    level: Callable                       # (document, user) -> "" | view | comment | edit
    publish: Callable | None = None       # (document, actor) -> document: sends the content back to the owner
    origin: Callable | None = None        # (document) -> {"label", "href"}: where it comes from


SOURCES: dict[str, Source] = {}


@dataclass(frozen=True)
class Extra:
    """Something an add-on brings to the lists of documents, e.g. filing in the archives."""
    offered: Callable                     # (user, entity id) -> is it proposed to this person
    cards: Callable                       # (document ids, user) -> {document id: what the screens show of it}


EXTRAS: dict[str, Extra] = {}


def extras(ids: list[int], user, entity_id: int) -> tuple[list[str], dict[int, dict]]:
    """(names proposed to the person, {document id: {name: value}})."""
    on = [name for name, x in EXTRAS.items() if x.offered(user, entity_id)]
    found: dict[int, dict] = {}
    for name in on:
        for pk, value in EXTRAS[name].cards(ids, user).items():
            found.setdefault(pk, {})[name] = value
    return on, found


def source_of(d: Document) -> Source | None:
    return SOURCES.get(d.source.split(":", 1)[0]) if d.source else None


def setting(key: str, entity_id: int):
    return get_setting(M, key, entity=entity_id)


def actor_of(obj):
    return obj.updated_by or obj.created_by


# ── RG01–RG03 Rights ───────────────────────────────────────────────────────────────────────────
def user_units(user) -> list[int]:
    from omni.core.models import Assignment
    today = timezone.localdate()
    return list(Assignment.objects.filter(user=user, starts_on__lte=today).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values_list("position__unit_id", flat=True))


def _to_me(user):
    """Shares in force addressed to the user: by name, through a unit, or to a whole entity they belong to."""
    from omni.core.permissions import accessible_entities
    return Share.objects.filter(archived_at__isnull=True, entity__in=accessible_entities(user)).filter(
        Q(until__isnull=True) | Q(until__gte=timezone.localdate())).filter(
        Q(user=user) | Q(unit_id__in=user_units(user)) | Q(everyone=True))


def shared_folders(user) -> dict[int, int]:
    """{folder id: rank} of the folders shared with the user and of every folder under them (RG02)."""
    ranks: dict[int, int] = {}
    for fid, level in _to_me(user).filter(folder__isnull=False).values_list("folder_id", "level"):
        ranks[fid] = max(ranks.get(fid, 0), RANK[level])
    wave = dict(ranks)
    while wave:
        below: dict[int, int] = {}
        for pk, parent in Folder.objects.filter(parent_id__in=wave).values_list("pk", "parent_id"):
            if wave[parent] > ranks.get(pk, 0):
                ranks[pk] = below[pk] = wave[parent]
        wave = below
    return ranks


def folder_rank(folder: Folder | None, user) -> int:
    if folder is None:
        return 0
    if folder.owner_id == user.pk:
        return RANK["owner"]
    return shared_folders(user).get(folder.pk, 0)


def rank(d: Document, user) -> int:
    if not getattr(user, "is_authenticated", False):
        return 0
    if d.source:
        src = source_of(d)
        return RANK[src.level(d, user) or ""] if src else 0
    if d.owner_id == user.pk:
        return RANK["owner"]
    levels = [RANK[x] for x in _to_me(user).filter(document=d).values_list("level", flat=True)]
    if d.folder_id:
        levels.append(folder_rank(d.folder, user))
    return max(levels, default=0)


def need(d: Document, user, level: str) -> int:
    """RG01–RG03: the module right of the position AND the right on this document."""
    verb = "view_document" if level in ("view", "comment") else "change_document"
    r = rank(d, user)
    if r < RANK[level] or not has_perm(user, P + verb, entity_id=d.entity_id):
        raise PermissionDenied(f"{M}.{verb}")
    require(not d.trashed_at or r == RANK["owner"], "RG08", _("This document is in the trash."))
    return r


def visible_documents(user):
    """Every document the user may open (trash excluded for the others)."""
    mine = Q(owner=user, source="")
    direct = Q(pk__in=_to_me(user).filter(document__isnull=False).values("document_id"))
    below = Q(folder_id__in=list(shared_folders(user)))
    return Document.objects.filter(mine | ((direct | below) & Q(trashed_at__isnull=True, source="")))


def visible_folders(user):
    return Folder.objects.filter(Q(owner=user) | Q(pk__in=list(shared_folders(user))))


# ── SD01 Folders and documents ─────────────────────────────────────────────────────────────────
def used_bytes(user, entity_id: int) -> int:
    docs = Document.objects.filter(owner=user, entity_id=entity_id)
    return (docs.aggregate(n=Sum("size"))["n"] or 0) + (
        Asset.objects.filter(document__in=docs).aggregate(n=Sum("size"))["n"] or 0)


def _room(user, entity_id: int, size: int) -> None:
    """RG04: size of one file, then room left for the owner."""
    biggest = setting("max_file_mb", entity_id)
    require(size <= biggest * 1024 * 1024, "RG04", _("File too large (max %(n)s MB).") % {"n": biggest}, "file")
    quota = setting("quota_mb", entity_id)
    require(used_bytes(user, entity_id) + size <= quota * 1024 * 1024, "RG04",
            _("Your office is full (%(n)s MB). Empty your trash or ask for more room.") % {"n": quota}, "file")


def folder_rules(f: Folder, created: bool) -> None:
    actor = actor_of(f)
    if created:
        f.owner = f.parent.owner if f.parent_id else actor
    old = None if created else Folder.objects.get(pk=f.pk)
    if old and folder_rank(old, actor) < RANK["edit"]:
        raise PermissionDenied(f"{M}.change_folder")
    if f.parent_id and (created or old.parent_id != f.parent_id):
        if folder_rank(f.parent, actor) < RANK["edit"]:
            raise PermissionDenied(f"{M}.change_folder")
        require(f.parent.owner_id == f.owner_id, "RG05", _("Move a folder only among your own folders."), "parent_id")
    p, depth = f.parent, 0
    while p is not None:
        require(p.pk != f.pk, "RG05", _("A folder cannot be inside itself."), "parent_id")
        p, depth = p.parent, depth + 1
        require(depth < 20, "RG05", _("Too many folder levels."), "parent_id")


def document_rules(d: Document, created: bool) -> None:
    """RG05: the owner arranges their documents; someone who may edit a shared folder adds to it."""
    actor = actor_of(d)
    require(isinstance(d.tags, list) and all(isinstance(t, str) for t in d.tags), "RG05", _("Tags are texts."), "tags")
    d.tags = sorted({t.strip()[:40] for t in d.tags if t.strip()})
    if created:
        if d.folder_id and folder_rank(d.folder, actor) < RANK["edit"]:
            raise PermissionDenied(f"{M}.change_folder")
        d.owner = d.folder.owner if d.folder_id else actor
        if d.kind != "file" and d.content is None:
            kind = editor(d)
            d.content = kind.blank()
            d.text = kind.to_text(d.content)
        d.edited_at, d.edited_by = timezone.now(), actor
        return
    old = Document.objects.get(pk=d.pk)
    r = need(old, actor, "edit")
    require(d.kind == old.kind, "RG05", _("The type of a document does not change."), "kind")
    if d.folder_id != old.folder_id:
        require(r == RANK["owner"] and (d.folder is None or d.folder.owner_id == d.owner_id), "RG05",
                _("Only the owner moves a document, among their own folders."), "folder_id")


def editor(d: Document) -> kinds.Kind:
    kind = kinds.enabled(d.entity_id).get(d.kind)
    require(kind is not None, "RG06", _("The editor of this document is not installed."), "kind")
    return kind


def create(*, actor, entity_id: int, name: str, kind: str = "file", folder: Folder | None = None, content=None,
           source: str = "", tags: list | None = None, template: Template | None = None,
           color: str = "") -> Document:
    if not has_perm(actor, P + "add_document", entity_id=entity_id):
        raise PermissionDenied(P + "add_document")
    d = Document(entity_id=entity_id, name=(name or "").strip()[:190] or _("Untitled"), kind=kind, folder=folder,
                 content=content, source=source, created_by=actor, updated_by=actor, tags=tags or [], color=color[:9])
    if template is not None:
        d.content = template.content
    document_rules(d, True)
    if d.content is not None:
        d.text = _check(editor(d), d.content)
    d.save()
    return d


def _check(kind: kinds.Kind, content) -> str:
    """RG06: refuse an unusable content; returns its text."""
    require(len(json.dumps(content)) <= 20 * 1024 * 1024, "RG06", _("This document is too long."))
    try:
        if kind.validate:
            kind.validate(content)
        return kind.to_text(content)
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        require(False, "RG06", _("This content cannot be read by the editor."))
        raise AssertionError from e


def _store(entity_id: int, data: bytes, mime: str, purpose: str) -> tuple[str, str]:
    space, provider = storage.for_app(entity_id, M, purpose)
    key = f"office/{entity_id}/{timezone.localdate():%Y/%m}/{uuid.uuid4().hex}"
    return storage.space_ref(space), provider.save(key, io.BytesIO(data), len(data), mime)


def _load(where: str, ref: str, entity_id: int) -> bytes:
    return b"".join(storage.from_ref(where, entity_id).open(ref))


def context(d: Document, owner=None) -> kinds.Context:
    def read(src: str):
        m = re.search(r"/assets/(\d+)$", src or "")
        a = Asset.objects.filter(document=d, pk=int(m[1])).first() if m else None
        return (_load(a.where, a.storage_ref, a.entity_id), a.mime) if a else None
    return kinds.Context(add=lambda data, mime, name="": asset_src(add_asset(d, data, mime, name, d.owner)), read=read)


def asset_src(a: Asset) -> str:
    return f"/office/files/{a.document_id}/assets/{a.pk}"


def add_asset(d: Document, data: bytes, mime: str, name: str, actor) -> Asset:
    """RG04, RG07: only pictures, recognised from their content, never SVG (it may carry scripts)."""
    mime = sniff_picture(data) or ""
    require(mime in PICTURES, "RG07", _("Only PNG, JPEG, GIF and WebP pictures are accepted."), "file")
    _room(d.owner, d.entity_id, len(data))
    where, ref = _store(d.entity_id, data, mime, "assets")
    return Asset.objects.create(entity_id=d.entity_id, document=d, name=name[:190], mime=mime, size=len(data),
                                where=where, storage_ref=ref, created_by=actor)


def sniff_picture(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def extension(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


@transaction.atomic
def receive(*, actor, entity_id: int, file, folder: Folder | None = None, convert: bool = True) -> Document:
    """F02: a file sent by the person is kept as it is; when an editor reads its format, it is also opened in it."""
    name = re.sub(r"[\x00-\x1f/\\]", "_", file.name or "")[:190] or _("File")
    owner = folder.owner if folder else actor
    _room(owner, entity_id, file.size)
    data = file.read()
    d = create(actor=actor, entity_id=entity_id, name=name, folder=folder)
    d.filename, d.size, d.sha256 = name, len(data), hashlib.sha256(data).hexdigest()
    d.mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    d.where, d.storage_ref = _store(entity_id, data, d.mime, "files")
    d.text = _file_text(data, d.mime)
    d.save()
    if convert and kinds.for_extension(extension(name), entity_id):
        try:
            open_in_editor(d, actor, data=data)
        except BusinessRuleError:                        # RG09: damaged, protected or too large: kept as a plain file
            d.refresh_from_db()
    return d


def _file_text(data: bytes, mime: str) -> str:
    from omni.text_extract import extract
    try:
        return extract(data, mime)[:500_000]
    except Exception:                                    # noqa: BLE001 — an unreadable file is still kept
        return ""


@transaction.atomic
def open_in_editor(d: Document, actor, *, data: bytes | None = None) -> Document:
    """F03: import the original file into the editor of its format. The original stays downloadable (RG09)."""
    need(d, actor, "edit")
    require(d.kind == "file" and d.storage_ref, "RG09", _("This document is already open in an editor."))
    ext = extension(d.filename)
    kind = kinds.for_extension(ext, d.entity_id)
    require(kind is not None, "RG06", _("No installed editor opens this type of file."))
    data = data if data is not None else _load(d.where, d.storage_ref, d.entity_id)
    try:
        kinds.check_archive(data)
        with transaction.atomic():
            content = kind.importer(ext).load(data, context(d))
            text = _check(kind, content)
    except Exception as e:                               # noqa: BLE001 — any broken file ends in one clear message
        if getattr(e, "rule", "") in ("RG04", "RG07"):
            raise
        require(False, "RG09", _("This file is damaged or protected: it stays available for download."), "file")
    d.kind, d.content, d.text = kind.code, content, text
    if d.name == d.filename and "." in d.name:
        d.name = d.name.rsplit(".", 1)[0]
    _reset_live(d)
    d.edited_at, d.edited_by = timezone.now(), actor
    d.save()
    add_version(d, actor, Version.Reason.IMPORT, d.filename)
    return d


def publish(d: Document, actor) -> Document:
    """RG09: send the content back to the application the document comes from."""
    need(d, actor, "edit")
    src = source_of(d)
    require(src is not None and src.publish is not None, "RG09", _("This action is not possible here."))
    return src.publish(d, actor)


def original(d: Document) -> bytes:
    require(bool(d.storage_ref), "RG09", _("This document has no original file."))
    return _load(d.where, d.storage_ref, d.entity_id)


def export(d: Document, ext: str) -> tuple[bytes, str]:
    fmt = editor(d).exporter(ext)
    require(fmt is not None, "RG06", _("This document cannot be exported in this format."))
    return fmt.dump(d.content, context(d), d.name), fmt.mime


@transaction.atomic
def duplicate(d: Document, actor, data=None) -> Document:
    """F04: a personal copy, without the shares, the comments or the versions. `kind`: a note becomes a Word file."""
    need(d, actor, "view")
    kind = str((data or {}).get("kind") or d.kind)
    if kind != d.kind:
        require({kind, d.kind} == {"note", "word"} and kind in kinds.enabled(d.entity_id), "RG06",
                _("This document cannot be converted to that type."), "kind")
    if not has_perm(actor, P + "add_document", entity_id=d.entity_id):
        raise PermissionDenied(P + "add_document")
    pictures = list(d.assets.all())
    _room(actor, d.entity_id, d.size + sum(a.size for a in pictures))
    new = Document(entity_id=d.entity_id, owner=actor, created_by=actor, updated_by=actor, kind=kind,
                   name=d.name if kind != d.kind else (_("Copy of %(n)s") % {"n": d.name})[:190],
                   description=d.description, tags=d.tags,
                   color=d.color, text=d.text, filename=d.filename, mime=d.mime, size=d.size, sha256=d.sha256,
                   folder=d.folder if d.folder_id and d.folder.owner_id == actor.pk else None,
                   edited_at=timezone.now(), edited_by=actor)
    if d.storage_ref:
        new.where, new.storage_ref = _store(d.entity_id, original(d), d.mime, "files")
    new.save()
    raw = json.dumps(d.content)
    for a in pictures:
        copy = add_asset(new, _load(a.where, a.storage_ref, a.entity_id), a.mime, a.name, actor)
        raw = raw.replace(f'"{asset_src(a)}"', f'"{asset_src(copy)}"')
    new.content = json.loads(raw)
    new.save(update_fields=["content"])
    return new


def trash(d: Document, actor, data=None) -> Document:
    """RG08: only the owner throws a document away; it leaves the screens of everyone else at once."""
    require(not d.source, "RG08", _("This document is managed by another application."))
    if rank(d, actor) < RANK["owner"]:
        raise PermissionDenied(P + "change_document")
    d.trashed_at = timezone.now()
    d.save(update_fields=["trashed_at"])
    return d


def take_out(d: Document, actor, data=None) -> Document:
    if rank(d, actor) < RANK["owner"]:
        raise PermissionDenied(P + "change_document")
    d.trashed_at = None
    d.save(update_fields=["trashed_at"])
    return d


def purge(d: Document, actor=None) -> None:
    """RG08: definitive removal, from the trash only; the files go once the record is gone."""
    require(d.trashed_at is not None, "RG08", _("Put the document in the trash first."))
    if actor is not None and rank(d, actor) < RANK["owner"]:
        raise PermissionDenied(P + "change_document")
    files = [(d.where, d.storage_ref)] if d.storage_ref else []
    files += list(d.assets.values_list("where", "storage_ref"))
    entity_id = d.entity_id
    with transaction.atomic():
        for rows in (d.shares, d.links, d.versions, d.marks):    # first: the activity feed reads its name
            rows.all().delete()
        d.delete()

    def forget() -> None:
        for where, ref in files:
            try:
                storage.from_ref(where, entity_id).delete(ref)
            except Exception:                            # noqa: BLE001 — a storage failure never blocks the purge
                pass
    transaction.on_commit(forget)


@transaction.atomic
def remove_folder(f: Folder, actor, data=None) -> dict:
    """RG08: the documents of the folder and of its sub-folders go to the trash, then the folders disappear."""
    if f.owner_id != actor.pk:
        raise PermissionDenied(f"{M}.change_folder")
    ids, wave = [f.pk], [f.pk]
    while wave:
        wave = list(Folder.objects.filter(parent_id__in=wave).values_list("pk", flat=True))
        ids += wave
    n = Document.objects.filter(folder_id__in=ids).update(trashed_at=timezone.now(), folder=None)
    Share.objects.filter(folder_id__in=ids).delete()
    f.delete()
    return {"documents": n, "folders": len(ids)}


def mark(d: Document, actor, *, starred: bool | None = None, opened: bool = False) -> PersonalMark:
    m, _created = PersonalMark.objects.get_or_create(document=d, user=actor, defaults={"entity_id": d.entity_id})
    if starred is not None:
        m.starred = starred
    if opened:
        m.opened_at = timezone.now()
    m.save()
    return m


def star(d: Document, actor, data: dict) -> dict:
    need(d, actor, "view")
    return {"starred": mark(d, actor, starred=bool(data.get("starred", True))).starred}


def keep(d: Document, actor, data: dict) -> PersonalMark:
    """F17: pin, put away, reminder. Personal: the other people of a shared note do not see it."""
    need(d, actor, "view")
    m, _created = PersonalMark.objects.get_or_create(document=d, user=actor, defaults={"entity_id": d.entity_id})
    if "pinned" in data:
        m.pinned = bool(data["pinned"])
        if m.pinned:
            m.put_away_at = None
    if "away" in data:
        m.put_away_at = timezone.now() if data["away"] else None
        if data["away"]:
            m.pinned = False
    if "remind_at" in data:
        raw = data["remind_at"]
        when = parse_datetime(raw) if isinstance(raw, str) and raw else None
        require(not raw or when is not None, "RG17", _("This date cannot be read."), "remind_at")
        if when is not None:
            when = when if timezone.is_aware(when) else timezone.make_aware(when)
            require(when > timezone.now(), "RG17", _("Choose a time to come."), "remind_at")
        repeat = str(data.get("repeat") or "") if when else ""
        require(not repeat or repeat in Repeat.values, "RG17", _("This repetition does not exist."), "repeat")
        m.remind_at, m.repeat = when, repeat
    m.save()
    return m


def fill(d: Document, actor, content) -> Document:
    """Content of a note just created (its picture had to exist first). Later changes go through the editor."""
    need(d, actor, "owner")
    text = _check(editor(d), content)
    with transaction.atomic():
        d = lock(d)
        require(not d.seeded and not d.versions.exists(), "RG12", _("This document is already open for edition."))
        d.content, d.text = content, text
        d.save(update_fields=["content", "text"])
    return d


def next_time(when: dt.datetime, repeat: str, now: dt.datetime) -> dt.datetime | None:
    """The next time to come; a month that is too short gives its last day, without shifting the following ones."""
    if repeat not in Repeat.values:
        return None
    local = timezone.localtime(when)
    for i in range(1, 100_000):
        if repeat in (Repeat.DAY, Repeat.WEEK):
            day = local.date() + dt.timedelta(days=i * (7 if repeat == Repeat.WEEK else 1))
        else:
            month = local.month - 1 + i * (12 if repeat == Repeat.YEAR else 1)
            year, month = local.year + month // 12, month % 12 + 1
            day = dt.date(year, month, min(local.day, calendar.monthrange(year, month)[1]))
        out = timezone.make_aware(dt.datetime.combine(day, local.time()))
        if out > now:
            return out
    return None


def remind(entity_id: int) -> int:
    """N04: sends the reminders that are due, once each, then prepares the repeated ones."""
    now, sent = timezone.now(), 0
    due = PersonalMark.objects.filter(entity_id=entity_id, remind_at__lte=now).select_related("document", "user")
    for m in due.defer("document__content", "document__text"):
        # Two servers never send the same one: only the first changes the date.
        after = next_time(m.remind_at, m.repeat, now)
        if not PersonalMark.objects.filter(pk=m.pk, remind_at=m.remind_at).update(
                remind_at=after, repeat=m.repeat if after else ""):
            continue
        if m.document.trashed_at is None and m.user.is_active and rank(m.document, m.user):
            _tell(entity_id, None, [m.user_id], _("Reminder: %(n)s") % {"n": m.document.name}, m.document,
                  "office.reminder")
            sent += 1
    return sent


def relabel(actor, entity_id: int, old: str, new: str) -> int:
    """F17: renames a label on every document of the person; without a new name, removes it."""
    old, new, n = old.strip(), new.strip()[:40], 0
    require(bool(old), "RG05", _("Tags are texts."), "old")
    for d in Document.objects.filter(owner=actor, entity_id=entity_id,
                                     tags__icontains=json.dumps(old)).only("id", "tags"):
        if old in d.tags:
            tags = sorted({t for t in d.tags if t != old} | ({new} if new else set()))
            Document.objects.filter(pk=d.pk).update(tags=tags)
            n += 1
    return n


# ── SD02 Sharing ───────────────────────────────────────────────────────────────────────────────
def _tell(entity_id: int, actor, user_ids, title: str, d: Document | None, event: str) -> None:
    """N01–N03, through module 5 when it is installed."""
    from django.apps import apps
    if not apps.is_installed("modules.notifications"):
        return
    Notification = apps.get_model("omni_notifications", "Notification")
    Notification.objects.bulk_create([
        Notification(entity_id=entity_id, recipient_id=uid, kind="office", event=event, title=title[:200],
                     link=f"/office/{d.pk}" if d else "/office?view=shared", object_type="office.document",
                     object_id=str(d.pk) if d else "", params={})
        for uid in set(user_ids) if uid and uid != getattr(actor, "pk", None)])


def _who(user) -> str:
    return user.get_full_name() or user.get_username()


def share_rules(s: Share, created: bool) -> None:
    """RG10: who may share, with whom; one row per beneficiary and per target."""
    actor = actor_of(s)
    require(bool(s.document_id) != bool(s.folder_id), "RG10", _("Choose a document or a folder."))
    require(sum(map(bool, (s.user_id, s.unit_id, s.everyone))) == 1, "RG10",
            _("Choose a person, a unit or the whole entity."), "user_id")
    if s.document_id:
        require(not s.document.source, "RG10", _("The rights of this document come from another application."))
        r = rank(s.document, actor)
    else:
        r = folder_rank(s.folder, actor)
    if r < RANK["owner"] or not has_perm(actor, P + "share_document", entity_id=s.entity_id):
        raise PermissionDenied(P + "share_document")
    owner_id = (s.document or s.folder).owner_id
    require(s.user_id != owner_id, "RG10", _("This person already owns it."), "user_id")
    if s.user_id:
        require(entity_members(s.entity_id).filter(pk=s.user_id).exists()
                or get_user_model().objects.filter(pk=s.user_id, is_superuser=True).exists(), "RG10",
                _("This person does not work in the entity."), "user_id")
    require(s.until is None or s.until >= timezone.localdate(), "RG10", _("The end date is past."), "until")
    same = Share.objects.filter(document=s.document, folder=s.folder, user=s.user, unit=s.unit, everyone=s.everyone,
                                archived_at__isnull=True).exclude(pk=s.pk)
    require(not same.exists(), "RG10", _("Already shared: change the existing right."), "user_id")


@transaction.atomic
def share(*, actor, document: Document | None = None, folder: Folder | None = None, user_id=None, unit_id=None,
          everyone: bool = False, level: str = "view", until=None) -> Share:
    target = document or folder
    s = Share.objects.filter(document=document, folder=folder, user_id=user_id, unit_id=unit_id,
                             everyone=everyone, archived_at__isnull=True).first()
    created = s is None
    s = s or Share(entity_id=target.entity_id, document=document, folder=folder, user_id=user_id, unit_id=unit_id,
                   everyone=everyone, created_by=actor)
    s.level, s.until, s.updated_by = level, until or None, actor
    s.full_clean(exclude=["entity"])
    share_rules(s, created)
    s.save()
    if created:
        on_shared(s, actor)
    return s


def on_shared(s: Share, actor) -> None:
    title = _("%(who)s shared « %(doc)s » with you") % {"who": _who(actor), "doc": s.document or s.folder}
    if s.user_id:
        _tell(s.entity_id, actor, [s.user_id], title, s.document, "office.document.shared")
    emit(P + "document.shared", payload(s, actor, document_id=s.document_id, folder_id=s.folder_id))


def unshare(s: Share, actor, data=None) -> dict:
    """The owner takes a right back; a person may also leave what was shared with them by name."""
    r = rank(s.document, actor) if s.document_id else folder_rank(s.folder, actor)
    if r < RANK["owner"] and s.user_id != actor.pk:
        raise PermissionDenied(P + "share_document")
    s.delete()
    return {"removed": True}


def may_link(actor, entity_id: int) -> bool:
    """RG11: a link opens without an account, so it has its own right, on top of sharing with colleagues."""
    return (setting("links_enabled", entity_id) and has_perm(actor, P + "share_document", entity_id=entity_id)
            and has_perm(actor, P + "add_sharelink", entity_id=entity_id))


def make_link(d: Document, actor, data: dict) -> dict:
    """RG11: dated link, at most P07 days; the token is shown once."""
    require(not d.source, "RG10", _("The rights of this document come from another application."))
    if rank(d, actor) < RANK["owner"] or not has_perm(actor, P + "share_document", entity_id=d.entity_id):
        raise PermissionDenied(P + "share_document")
    require(setting("links_enabled", d.entity_id), "RG11", _("Links are not allowed in this entity."))
    if not may_link(actor, d.entity_id):
        raise PermissionDenied(P + "add_sharelink")
    longest = setting("link_max_days", d.entity_id)
    try:
        days = int(data.get("days") or min(7, longest))
    except (TypeError, ValueError):
        days = 0
    require(1 <= days <= longest, "RG11", _("Choose between 1 and %(n)s days.") % {"n": longest}, "days")
    level = data.get("level") or "view"
    require(level in ("view", "comment", "edit"), "RG11", _("Unknown right."), "level")
    raw = secrets.token_urlsafe(24)
    link = ShareLink.objects.create(entity_id=d.entity_id, document=d, level=level, created_by=actor,
                                    can_download=bool(data.get("can_download", True)),
                                    token_hash=hashlib.sha256(raw.encode()).hexdigest(),
                                    expires_at=timezone.now() + dt.timedelta(days=days))
    return {"id": link.pk, "token": raw, "path": f"/office/s/{raw}", "expires_at": link.expires_at.isoformat()}


def revoke_link(link: ShareLink, actor, data=None) -> ShareLink:
    if rank(link.document, actor) < RANK["owner"]:
        raise PermissionDenied(P + "share_document")
    link.revoked_at = link.revoked_at or timezone.now()
    link.save(update_fields=["revoked_at"])
    return link


def find_link(raw: str) -> ShareLink | None:
    link = ShareLink.objects.filter(token_hash=hashlib.sha256(raw.encode()).hexdigest(), revoked_at__isnull=True,
                                    expires_at__gt=timezone.now(), document__trashed_at__isnull=True
                                    ).select_related("document").first()
    return link if link and setting("links_enabled", link.entity_id) else None


def join_by_link(link: ShareLink, user) -> bool:
    """RG11: a member of the entity who opens the link receives its right until the link ends."""
    from omni.core.permissions import accessible_entities
    if not accessible_entities(user).filter(pk=link.entity_id).exists():
        return False
    d = link.document
    if rank(d, user) < RANK[link.level]:
        s = Share.objects.filter(document=d, user=user).first() or Share(entity_id=d.entity_id, document=d, user=user,
                                                                         created_by=link.created_by)
        s.level, s.until = link.level, timezone.localdate(link.expires_at)
        s.save()
    return True


# ── SD03 Live edition ──────────────────────────────────────────────────────────────────────────
def _reset_live(d: Document) -> None:
    """The server replaced the content: the editors reload it (RG12)."""
    if d.pk:
        Update.objects.filter(document=d).delete()
    d.epoch, d.seq, d.saved_seq, d.seeded = d.epoch + 1, 0, 0, False


def _push(d: Document, client: str, blobs: list[bytes]) -> None:
    for blob in blobs:
        Document.objects.filter(pk=d.pk).update(seq=F("seq") + 1)
        seq = Document.objects.values_list("seq", flat=True).get(pk=d.pk)
        Update.objects.create(document=d, epoch=d.epoch, seq=seq, client=client[:40], data=blob)


def lock(d: Document) -> Document:
    """Take the write lock first, then read the live state. The transaction must open on this write: SQLite refuses
    at once (without waiting) a transaction that read before writing while someone else writes."""
    Document.objects.filter(pk=d.pk).update(seq=F("seq"))
    return Document.objects.select_for_update().get(pk=d.pk)


def seed_live(d: Document, actor, *, epoch: int, client: str, state: bytes) -> bool:
    """RG12: the first editor turns the content into the live state; the others receive it (never twice)."""
    need(d, actor, "edit")
    with transaction.atomic():
        d = lock(d)
        if d.seeded or d.epoch != epoch:
            return False
        Document.objects.filter(pk=d.pk).update(seeded=True)
        _push(d, client, [state])
    return True


def push(d: Document, actor, *, epoch: int, client: str, blobs: list[bytes]) -> bool:
    need(d, actor, "edit")
    require(sum(map(len, blobs)) <= 8 * 1024 * 1024 and len(blobs) <= 50, "RG06", _("This change is too large."))
    with transaction.atomic():
        d = lock(d)
        if d.epoch != epoch or not d.seeded:
            return False
        _push(d, client, blobs)
    return True


def pull(d: Document, since: int) -> list[tuple[int, bytes]]:
    return [(s, bytes(b)) for s, b in Update.objects.filter(document=d, epoch=d.epoch, seq__gt=since)
            .order_by("seq").values_list("seq", "data")[:200]]


def save_live(d: Document, actor, *, epoch: int, upto: int, content, state: bytes) -> bool:
    """RG13: an editor saves the readable content and one merged state of everything up to `upto`."""
    need(d, actor, "edit")
    kind = editor(d)
    text = _check(kind, content)
    require(len(state) <= 40 * 1024 * 1024, "RG06", _("This document is too long."))
    with transaction.atomic():
        d = lock(d)
        if d.epoch != epoch or not d.seeded or not d.saved_seq < upto <= d.seq:
            return False                                     # replaced meanwhile, or someone saved something newer
        Update.objects.filter(document=d, epoch=epoch, seq__lt=upto).delete()
        Update.objects.filter(document=d, epoch=epoch, seq=upto).update(data=state, client="")
        d.content, d.text, d.saved_seq = content, text, upto
        d.edited_at, d.edited_by = timezone.now(), actor
        d.save(update_fields=["content", "text", "saved_seq", "edited_at", "edited_by"])
        last = d.versions.first()
        wait = dt.timedelta(minutes=setting("auto_version_minutes", d.entity_id))
        if last is None or timezone.now() - last.created_at >= wait:
            add_version(d, actor, Version.Reason.AUTO)
    return True


# ── SD03 Versions ──────────────────────────────────────────────────────────────────────────────
def add_version(d: Document, actor, reason: str, label: str = "") -> Version | None:
    """RG14: a version is written only when the content changed; old automatic ones are dropped beyond P05."""
    digest = hashlib.sha256(json.dumps(d.content, sort_keys=True).encode()).hexdigest()
    last = d.versions.first()
    if last and last.digest == digest:
        if label and reason == Version.Reason.NAMED:
            last.label, last.reason = label[:150], reason
            last.save(update_fields=["label", "reason"])
            return last
        if reason == Version.Reason.AUTO:
            return None
    v = Version.objects.create(entity_id=d.entity_id, document=d, number=(last.number if last else 0) + 1,
                               reason=reason, label=label[:150], content=d.content, text=d.text, digest=digest,
                               created_by=actor)
    keep = setting("max_auto_versions", d.entity_id)
    old = list(d.versions.filter(reason=Version.Reason.AUTO).values_list("pk", flat=True)[keep:])
    Version.objects.filter(pk__in=old).delete()
    return v


@transaction.atomic
def name_version(d: Document, actor, data: dict) -> Version:
    need(d, actor, "edit")
    label = str(data.get("label") or "").strip()
    require(bool(label), "RG14", _("Give this version a name."), "label")
    require(d.content is not None, "RG14", _("Only documents open in an editor have versions."))
    return add_version(d, actor, Version.Reason.NAMED, label)


def replace_content(d: Document, actor, content, *, reason: str, label: str = "") -> Document:
    """RG12, RG14: the present state is kept as a version, then replaced for everyone."""
    need(d, actor, "edit")
    text = _check(editor(d), content)
    with transaction.atomic():
        d = lock(d)
        if d.content is not None:
            add_version(d, actor, Version.Reason.AUTO)
        d.content, d.text = content, text
        _reset_live(d)
        d.edited_at, d.edited_by = timezone.now(), actor
        d.save()
        add_version(d, actor, reason, label)
        emit(P + "document.changed", payload(d, actor))
    return d


def restore_version(d: Document, actor, data: dict) -> Document:
    v = d.versions.filter(number=_int(data.get("number"))).first()
    require(v is not None, "RG14", _("Unknown version."), "number")
    return replace_content(d, actor, v.content, reason=Version.Reason.RESTORE,
                           label=_("Version %(n)s restored") % {"n": v.number})


def _int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def compare(before: str, after: str) -> list[dict]:
    """F09: lines added, removed and kept between two texts (long kept passages are shortened)."""
    a, b, out = before.splitlines(), after.splitlines(), []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            kept = a[i1:i2]
            if len(kept) > 6:
                out += [{"op": "same", "text": x} for x in kept[:2]] + [{"op": "skip", "count": len(kept) - 4}] \
                    + [{"op": "same", "text": x} for x in kept[-2:]]
            else:
                out += [{"op": "same", "text": x} for x in kept]
            continue
        out += [{"op": "del", "text": x} for x in a[i1:i2]] + [{"op": "add", "text": x} for x in b[j1:j2]]
    return out[:4000]


# ── SD04 Comments and suggestions ──────────────────────────────────────────────────────────────
def comment_rules(c: Comment, created: bool) -> None:
    """RG15: who may comment writes; only the author changes their text; a closed thread is not answered."""
    actor = actor_of(c)
    need(c.document, actor, "comment")
    c.author = c.author if c.author_id else actor
    if not created and c.author_id != actor.pk:
        raise PermissionDenied(f"{M}.change_comment")
    require(bool(c.body.strip()) or c.is_suggestion, "RG15", _("Write a comment first."), "body")
    if c.parent_id:
        require(c.parent.document_id == c.document_id and not c.parent.parent_id, "RG15", _("Unknown thread."))
        require(c.parent.status == "open", "RG15", _("This thread is closed."))
        c.is_suggestion = False


@transaction.atomic
def add_comment(d: Document, actor, data: dict) -> Comment:
    c = Comment(entity_id=d.entity_id, document=d, created_by=actor, updated_by=actor, author=actor,
                parent_id=_int(data.get("parent_id")) or None, body=str(data.get("body") or "")[:8000],
                quote=str(data.get("quote") or "")[:500], anchor=data.get("anchor") or None,
                is_suggestion=bool(data.get("is_suggestion")), replacement=str(data.get("replacement") or "")[:20000])
    if c.parent_id:
        require(Comment.objects.filter(pk=c.parent_id, document=d).exists(), "RG15", _("Unknown thread."))
    comment_rules(c, True)
    c.save()
    on_comment(c, actor)
    return c


def on_comment(c: Comment, actor) -> None:
    """N02 owner and people of the thread; N03 people mentioned (@username) who may open the document."""
    d = c.document
    names = set(re.findall(r"@([\w.+-]+)", c.body))
    told = {u.pk for u in get_user_model().objects.filter(username__in=names) if rank(d, u)} if names else set()
    _tell(d.entity_id, actor, told, _("%(who)s mentioned you in « %(doc)s »") % {"who": _who(actor), "doc": d}, d,
          "office.comment.mention")
    thread = {d.owner_id}
    if c.parent_id:
        thread |= {c.parent.author_id, *c.parent.replies.values_list("author_id", flat=True)}
    _tell(d.entity_id, actor, thread - told, _("%(who)s commented « %(doc)s »") % {"who": _who(actor), "doc": d}, d,
          "office.comment.added")
    emit(P + "comment.added", payload(c, actor, document_id=d.pk))


def close_comment(c: Comment, actor, data: dict) -> Comment:
    """RG15: a thread is resolved by its author or an editor; a suggestion is accepted or refused by an editor."""
    status = str(data.get("status") or "resolved")
    allowed = ("accepted", "refused", "open") if c.is_suggestion else ("resolved", "open")
    require(status in allowed and not c.parent_id, "RG15", _("This action is not possible here."), "status")
    need(c.document, actor, "comment" if c.author_id == actor.pk and status != "accepted" else "edit")
    c.status, c.closed_by = status, None if status == "open" else actor
    c.save(update_fields=["status", "closed_by"])
    return c


# ── Native access for the AI base and the integrations ─────────────────────────────────────────
def read_text(d: Document, actor, data=None) -> dict:
    need(d, actor, "view")
    kind = kinds.KINDS.get(d.kind)
    return {"name": d.name, "kind": d.kind, "text": d.text[:200_000], "editable": bool(kind)}


def write_markdown(d: Document, actor, data: dict) -> Document:
    """Replace (or complete, with append) the content from a Markdown text; the previous state stays a version."""
    kind = editor(d)
    require(kind.from_markdown is not None, "RG06", _("This type of document is not written from a text."))
    text = str(data.get("markdown") or "")
    require(bool(text.strip()), "RG06", _("Write a text first."), "markdown")
    new = kind.from_markdown(text)
    if data.get("append") and d.content:
        key = next(k for k in ("content", "slides", "sheets") if k in new)
        new = {**d.content, key: [*d.content.get(key, []), *new[key]]}
    return replace_content(d, actor, new, reason=Version.Reason.NAMED, label=_("Text written by an application"))


# ── Exploitation ───────────────────────────────────────────────────────────────────────────────
@transaction.atomic
def hand_over(*, actor, entity_id: int, giver, receiver) -> dict:
    """RG16: when someone leaves, an administrator gives all their documents to another person, without reading them."""
    if not has_perm(actor, P + "transfer_document", entity_id=entity_id):
        raise PermissionDenied(P + "transfer_document")
    require(giver.pk != receiver.pk, "RG16", _("Choose two different people."), "to")
    require(entity_members(entity_id).filter(pk=receiver.pk).exists() or receiver.is_superuser, "RG16",
            _("This person does not work in the entity."), "to")
    folders = Folder.objects.filter(owner=giver, entity_id=entity_id)
    docs = Document.objects.filter(owner=giver, entity_id=entity_id)
    if folders.exists() or docs.exists():
        root = Folder.objects.create(entity_id=entity_id, owner=receiver, created_by=actor,
                                     name=(_("Documents of %(n)s") % {"n": _who(giver)})[:190])
        folders.filter(parent__isnull=True).update(parent=root)
        docs.filter(folder__isnull=True, source="").update(folder=root)
    n = docs.count()
    Share.objects.filter(Q(document__in=docs) | Q(folder__in=folders), user=receiver).delete()
    folders.update(owner=receiver)
    docs.update(owner=receiver)
    emit(P + "documents.transferred", {"entity_id": entity_id, "from_id": giver.pk, "to_id": receiver.pk, "count": n,
                                       "actor_id": actor.pk})
    return {"documents": n}


def daily(entity_id: int) -> dict:
    """RG08 purge of the trash after P03 days; RG11 links ended for 90 days are forgotten."""
    limit = timezone.now() - dt.timedelta(days=setting("trash_days", entity_id))
    purged = 0
    for d in Document.objects.filter(entity_id=entity_id, trashed_at__lt=limit):
        purge(d)
        purged += 1
    links = ShareLink.objects.filter(entity_id=entity_id, expires_at__lt=timezone.now() - dt.timedelta(days=90))
    ended = links.delete()[0]
    shares = Share.objects.filter(entity_id=entity_id, until__lt=timezone.localdate()).delete()[0]
    return {"purged": purged, "links": ended, "shares": shares}
