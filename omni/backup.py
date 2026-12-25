"""Per-app backups of one entity (module 141, engine in the core).

A backup of app M for entity E holds every record of M's own tables that belongs to E (directly by its
`entity`, or through a parent of the same app), in one main archive:

- manifest.json  app, version, migrations, entity, counts, files, SHA-256 of every member and part;
- schema.sql     CREATE TABLE of the app's tables (read by any database tool);
- data.sql       the rows as INSERT statements (same);
- data.jsonl     the rows Omni reads back on import: one {"table", "pk", "fields", "m2m", "ext"} per line;

and the linked files (FileField) in parts of at most `part_size` bytes (…-files-001.zip, -002.zip…).

Import never runs the SQL: it reads data.jsonl, table by table and field by field, so rights, tables and
entity stay under control. Older backups are brought up to the installed version by the upgrade steps the
module declares in `<module>/backup.py` (UPGRADES = [("0.1.0", "0.2.0", fn(rows) -> rows)]); a field added
since keeps its default, a field removed since is dropped and reported. A newer backup is refused.

Two modes, chosen by the target entity:
- restore (same entity): records are updated in place by their id, missing ones created, extra ones deleted
  (links from other apps keep working);
- copy (another entity): new records, links inside the app rewired, links to other apps (a contact, a
  product…) looked up by name or code in the target entity, else left empty and reported.
"""
from __future__ import annotations

import base64
import datetime as dt
import functools
import hashlib
import io
import json
import uuid
import zipfile
from dataclasses import dataclass, field
from decimal import Decimal
from importlib import import_module
from pathlib import Path
from typing import Any

from django.apps import apps
from django.conf import settings
from django.core.files.base import ContentFile
from django.db import connection, models, transaction
from django.db.migrations.recorder import MigrationRecorder
from django.utils import timezone

FORMAT = 1
CORE_APPS = {"omni_core", "auth", "contenttypes", "admin", "sessions", "authtoken"}
# Field names tried, in order, to find a record of another app again in the target entity (copy mode).
NATURAL = ("code", "sku", "number", "email", "plate", "reference", "name", "full_name", "title", "label")
MAX_DEPTH = 4


class BackupError(Exception):
    """A backup that cannot be read or imported: the message says why, in French."""


# ── Which tables, and how they reach the entity ─────────────────────────────────────────────────

def app_config(module: str):
    for cfg in apps.get_app_configs():
        if cfg.name.split(".")[-1] == module and cfg.name.startswith(("modules.", "addons.")):
            return cfg
    raise BackupError(f"Application inconnue : {module}")


def _entity_path(model, own: set, depth: int = 0) -> str | None:
    """ORM path from `model` to its entity id: "entity_id", or "order__entity_id" through a parent."""
    names = {f.name: f for f in model._meta.concrete_fields}
    f = names.get("entity")
    if f is not None and f.many_to_one and f.related_model._meta.label_lower == "omni_core.entity":
        return "entity_id"
    if depth >= MAX_DEPTH:
        return None
    for f in model._meta.concrete_fields:
        if f.many_to_one and f.related_model in own and f.related_model is not model and not f.null:
            sub = _entity_path(f.related_model, own, depth + 1)
            if sub:
                return f"{f.name}__{sub}"
    return None


@dataclass
class Table:
    model: type[models.Model]
    path: str

    @property
    def label(self) -> str:
        return self.model._meta.label_lower


def plan(module: str) -> tuple[list[Table], list[str]]:
    """Tables of the app in an order where a record's required parents come first; tables left out."""
    cfg = app_config(module)
    own = {m for m in cfg.get_models() if not m._meta.proxy and m._meta.managed}
    tables, skipped = {}, []
    for m in own:
        path = _entity_path(m, own)
        if path:
            tables[m] = Table(m, path)
        else:
            skipped.append(m._meta.label_lower)
    ordered, done = [], set()

    def visit(m, stack=()):
        if m in done or m in stack:
            return
        for f in m._meta.concrete_fields:
            if f.many_to_one and f.related_model in tables and f.related_model is not m:
                visit(f.related_model, (*stack, m))        # optional parents too, unless in a cycle
        done.add(m)
        ordered.append(tables[m])

    for m in sorted(tables, key=lambda x: x._meta.label_lower):
        visit(m)
    return ordered, sorted(skipped)


@functools.cache
def backupable(module: str) -> bool:
    try:
        return bool(plan(module)[0])
    except BackupError:
        return False


def version_of(module: str) -> str:
    return str(settings.OMNI_GRAPH.manifests[module].version) if module in settings.OMNI_GRAPH.manifests else "0"


def _v(text: str) -> tuple[int, ...]:
    out = []
    for part in str(text).split("."):
        digits = "".join(c for c in part if c.isdigit())
        out.append(int(digits or 0))
    return tuple(out)


# ── Values ──────────────────────────────────────────────────────────────────────────────────────

def _dump(f, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(f, models.FileField):
        return getattr(value, "name", value) or None
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, (Decimal, uuid.UUID)):
        return str(value)
    if isinstance(value, (bytes, memoryview)):
        return {"base64": base64.b64encode(bytes(value)).decode()}
    return value


def _load(f, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, dict) and set(value) == {"base64"}:
        return base64.b64decode(value["base64"])
    if isinstance(f, models.DateTimeField):
        return dt.datetime.fromisoformat(value)
    if isinstance(f, models.DateField):
        return dt.date.fromisoformat(value)
    if isinstance(f, models.TimeField):
        return dt.time.fromisoformat(value)
    if isinstance(f, models.DecimalField):
        return Decimal(value)
    return value


def _sql(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return "'" + str(value).replace("'", "''") + "'"


def _natural(obj) -> dict | None:
    for name in NATURAL:
        value = getattr(obj, name, None)
        if isinstance(value, str) and value:
            return {"field": name, "value": value}
    return None


# ── Export ──────────────────────────────────────────────────────────────────────────────────────

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _schema_sql(tables: list[Table]) -> str:
    out = [f"-- Omni backup format {FORMAT}: tables of the app (for reading; Omni imports data.jsonl)."]
    for t in tables:
        cols = []
        for f in t.model._meta.concrete_fields:
            kind = f.db_type(connection) or "text"
            flags = ("" if f.null else " NOT NULL") + (" PRIMARY KEY" if f.primary_key else "")
            cols.append(f'  "{f.column}" {kind}{flags}')
        out.append(f'CREATE TABLE "{t.model._meta.db_table}" (\n' + ",\n".join(cols) + "\n);")
    return "\n\n".join(out) + "\n"


def rows(module: str, entity_id: int):
    """(table, obj) of every record of the app that belongs to the entity, parents first."""
    tables, _ = plan(module)
    for t in tables:
        for obj in t.model._default_manager.filter(**{t.path: entity_id}).order_by("pk"):
            yield t, obj


def export(module: str, entity, folder: Path, *, part_size: int, stamp: str, progress=None) -> dict:
    """Write the main archive and the file parts in `folder`; return the manifest."""
    tables, skipped = plan(module)
    own = {t.model for t in tables}
    jsonl, sql, files, counts = io.StringIO(), io.StringIO(), [], {}
    sql.write(f"-- Omni backup of {module} for entity {entity.pk} ({entity.name}), {stamp}.\n")
    total = sum(t.model._default_manager.filter(**{t.path: entity.pk}).count() for t in tables) or 1
    done = 0
    for t, obj in rows(module, entity.pk):
        fields, ext = {}, {}
        for f in t.model._meta.concrete_fields:
            if f.primary_key:
                continue
            value = _dump(f, getattr(obj, f.attname))
            fields[f.attname] = value
            if isinstance(f, models.FileField) and value:
                files.append({"table": t.label, "pk": _dump(t.model._meta.pk, obj.pk), "field": f.attname,
                              "name": value})
            if f.many_to_one and value is not None and f.related_model not in own \
                    and f.related_model._meta.app_label not in CORE_APPS:
                target = getattr(obj, f.name, None)
                hint = _natural(target) if target is not None else None
                if hint:
                    ext[f.attname] = {"model": f.related_model._meta.label_lower, **hint}
        m2m = {f.name: list(getattr(obj, f.name).values_list("pk", flat=True))
               for f in t.model._meta.many_to_many if f.remote_field.through._meta.auto_created}
        line = {"table": t.label, "pk": _dump(t.model._meta.pk, obj.pk), "fields": fields}
        if m2m:
            line["m2m"] = m2m
        if ext:
            line["ext"] = ext
        jsonl.write(json.dumps(line, ensure_ascii=False) + "\n")
        column = {f.attname: f.column for f in t.model._meta.concrete_fields}
        cols = ", ".join('"' + c + '"' for c in [t.model._meta.pk.column] + [column[a] for a in fields])
        vals = [_sql(line["pk"])] + [_sql(v) for v in fields.values()]
        sql.write(f'INSERT INTO "{t.model._meta.db_table}" ({cols})'
                  f' VALUES ({", ".join(vals)});\n')
        counts[t.label] = counts.get(t.label, 0) + 1
        done += 1
        if progress and done % 200 == 0:
            progress(int(80 * done / total))

    base = f"{module}-{stamp}"
    parts = _write_parts(files, folder, base, part_size)
    members = {"schema.sql": _schema_sql(tables).encode(), "data.sql": sql.getvalue().encode(),
               "data.jsonl": jsonl.getvalue().encode()}
    recorder = MigrationRecorder(connection)
    label = app_config(module).label
    manifest = {
        "format": FORMAT, "module": module, "version": version_of(module),
        "migrations": sorted(recorder.migration_qs.filter(app=label).values_list("name", flat=True))
        if recorder.has_table() else [],
        "entity": {"id": entity.pk, "name": entity.name}, "created_at": timezone.now().isoformat(),
        "counts": counts, "skipped_tables": skipped, "files": files, "parts": parts,
        "members": {name: _sha(data) for name, data in members.items()},
    }
    main = folder / f"{base}.zip"
    with zipfile.ZipFile(main, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        for name, data in members.items():
            z.writestr(name, data)
    manifest["main"] = {"name": main.name, "size": main.stat().st_size, "sha256": _sha(main.read_bytes())}
    return manifest


def _write_parts(files: list[dict], folder: Path, base: str, part_size: int) -> list[dict]:
    """Files in zips of at most `part_size` bytes (a file bigger than that gets a part of its own)."""
    from django.core.files.storage import default_storage
    parts, current, size, n = [], None, 0, 0

    def close():
        if current is not None:
            current.close()
            path = folder / parts[-1]["name"]
            parts[-1].update(size=path.stat().st_size, sha256=_sha(path.read_bytes()))

    for item in files:
        try:
            with default_storage.open(item["name"], "rb") as fh:
                data = fh.read()
        except (FileNotFoundError, OSError):
            item["missing"] = True
            continue
        item.update(size=len(data), sha256=_sha(data))
        if current is None or (size and size + len(data) > part_size):
            close()
            n += 1
            parts.append({"name": f"{base}-files-{n:03d}.zip"})
            current = zipfile.ZipFile(folder / parts[-1]["name"], "w", zipfile.ZIP_STORED)
            size = 0
        current.writestr(item["name"], data)
        item["part"] = parts[-1]["name"]
        size += len(data)
    close()
    return parts


# ── Reading an archive ──────────────────────────────────────────────────────────────────────────

@dataclass
class Archive:
    manifest: dict
    lines: list[dict]
    parts: dict[str, Path] = field(default_factory=dict)


def read(main: Path, parts: list[Path]) -> Archive:
    """Open and check a backup: every member and part must match the SHA-256 of its manifest."""
    try:
        z = zipfile.ZipFile(main)
        manifest = json.loads(z.read("manifest.json"))
    except (zipfile.BadZipFile, KeyError, ValueError) as e:
        raise BackupError("Ce fichier n'est pas une sauvegarde Omni (manifest.json illisible).") from e
    if manifest.get("format") != FORMAT:
        raise BackupError(f"Format de sauvegarde {manifest.get('format')} non pris en charge.")
    for name, sha in manifest.get("members", {}).items():
        try:
            data = z.read(name)
        except KeyError as e:
            raise BackupError(f"Fichier {name} absent de l'archive.") from e
        if _sha(data) != sha:
            raise BackupError(f"L'archive a été modifiée : l'empreinte de {name} ne correspond pas.")
    lines = [json.loads(x) for x in z.read("data.jsonl").decode().splitlines() if x.strip()]
    by_name = {p.name: p for p in parts}
    found = {}
    for part in manifest.get("parts", []):
        path = by_name.get(part["name"])
        if path is None:
            continue
        if _sha(path.read_bytes()) != part["sha256"]:
            raise BackupError(f"La partie {part['name']} a été modifiée ou est incomplète.")
        found[part["name"]] = path
    return Archive(manifest, lines, found)


def missing_parts(archive: Archive) -> list[str]:
    return [p["name"] for p in archive.manifest.get("parts", []) if p["name"] not in archive.parts]


# ── Versions ────────────────────────────────────────────────────────────────────────────────────

def upgrade(archive: Archive, report: dict) -> None:
    """Bring the rows of an older backup to the installed version (module's UPGRADES, then field check)."""
    m = archive.manifest
    module, have, now = m["module"], m["version"], version_of(m["module"])
    if _v(have) > _v(now):
        raise BackupError(f"Sauvegarde faite avec {module} {have}, plus récente que la version installée ({now}).")
    report["from_version"], report["to_version"] = have, now
    if _v(have) < _v(now):
        try:
            steps = getattr(import_module(f"{app_config(module).name}.backup"), "UPGRADES", [])
        except ModuleNotFoundError:
            steps = []
        for src, dst, fn in sorted(steps, key=lambda s: _v(s[0])):
            if _v(have) <= _v(src) and _v(dst) <= _v(now):
                archive.lines = fn(archive.lines)
                report.setdefault("upgrades", []).append(f"{src} → {dst}")
    tables = {t.label: t.model for t in plan(module)[0]}
    dropped: dict[str, set] = {}
    for line in archive.lines:
        model = tables.get(line["table"])
        if model is None:
            dropped.setdefault(line["table"], set()).add("*")
            continue
        known = {f.attname for f in model._meta.concrete_fields}
        for name in [n for n in line["fields"] if n not in known]:
            line["fields"].pop(name)
            dropped.setdefault(line["table"], set()).add(name)
    if dropped:
        report["dropped_fields"] = {t: sorted(v) for t, v in dropped.items()}


# ── Import ──────────────────────────────────────────────────────────────────────────────────────

def apply(archive: Archive, entity, *, actor, simulate: bool, progress=None) -> dict:
    """Import into `entity` (restore when it is the entity of the backup, else copy). With `simulate`,
    everything runs then is rolled back. Returns the report: created, updated, deleted, refused…"""
    m = archive.manifest
    module = m["module"]
    mode = "restore" if m["entity"]["id"] == entity.pk else "copy"
    report: dict[str, Any] = {"mode": mode, "created": 0, "updated": 0, "deleted": 0, "refused": [],
                              "unlinked": [], "files": 0, "missing_files": 0}
    upgrade(archive, report)
    tables, _ = plan(module)
    models_by = {t.label: t for t in tables}
    order = {t.label: i for i, t in enumerate(tables)}
    lines = sorted(archive.lines, key=lambda x: order.get(x["table"], 999))
    remap: dict[tuple[str, Any], Any] = {}
    deferred: list[tuple[type, Any, str, str, Any]] = []   # (model, new pk, field, target table, old id)
    file_names = {(f["table"], f["pk"], f["field"]): f for f in m.get("files", [])}

    class Rollback(Exception):
        pass

    try:
        with transaction.atomic():
            seen: dict[str, set] = {}
            for i, line in enumerate(lines):
                t = models_by.get(line["table"])
                if t is None:
                    continue
                pk = _row(t, line, entity, mode, remap, deferred, report, models_by, file_names, archive)
                if pk is not None:
                    seen.setdefault(t.label, set()).add(pk)
                if progress and i % 200 == 0:
                    progress(int(90 * i / max(len(lines), 1)))
            for model, pk, attname, label, old in deferred:          # optional links to later rows
                new = remap.get((label, old))
                if new is not None:
                    model._default_manager.filter(pk=pk).update(**{attname: new})
            if mode == "restore":
                for t in reversed(tables):
                    extra = t.model._default_manager.filter(**{t.path: entity.pk}).exclude(
                        pk__in=seen.get(t.label, set()))
                    for obj in extra:
                        try:
                            with transaction.atomic():
                                obj.delete()
                            report["deleted"] += 1
                        except models.ProtectedError:
                            report["refused"].append({"table": t.label, "pk": str(obj.pk),
                                                      "reason": "utilisée par une autre application, gardée"})
            if simulate:
                raise Rollback
    except Rollback:
        pass
    report["refused"] = report["refused"][:200]
    report["unlinked"] = report["unlinked"][:200]
    return report


def _row(t: Table, line, entity, mode, remap, deferred, report, models_by, file_names, archive):
    model, opts = t.model, t.model._meta
    values: dict[str, Any] = {}
    later: list[tuple[str, str, Any]] = []
    for f in opts.concrete_fields:
        if f.primary_key or f.attname not in line["fields"]:
            continue
        raw = line["fields"][f.attname]
        if f.attname == "entity_id" and f.many_to_one:
            values[f.attname] = entity.pk
            continue
        if f.many_to_one and raw is not None:
            target = f.related_model._meta.label_lower
            if target in models_by:                                   # same app: rewired
                new = remap.get((target, raw))
                if new is None and f.null:                            # parent later in the file
                    values[f.attname] = None
                    later.append((f.attname, target, raw))
                    continue
                if new is None:
                    report["refused"].append({"table": t.label, "pk": str(line["pk"]),
                                              "reason": f"parent {target} absent"})
                    return None
                values[f.attname] = new
                continue
            values[f.attname] = _outside(f, raw, line.get("ext", {}).get(f.attname), entity, mode, report, t, line)
            if values[f.attname] is None and not f.null:
                report["refused"].append({"table": t.label, "pk": str(line["pk"]),
                                          "reason": f"lien {f.name} introuvable"})
                return None
            continue
        values[f.attname] = _load(f, raw)
        if isinstance(f, models.FileField) and raw:
            values[f.attname] = _file(archive, file_names.get((t.label, line["pk"], f.attname)), raw, report)
    old_pk = _load(opts.pk, line["pk"])
    try:
        with transaction.atomic():
            obj = None
            if mode == "restore":
                obj = model._default_manager.filter(pk=old_pk, **{t.path: entity.pk}).first()
            if obj is not None:
                model._default_manager.filter(pk=old_pk).update(**values)
                new_pk = old_pk
                report["updated"] += 1
            else:
                obj = model(**values)
                if mode == "restore" and not model._default_manager.filter(pk=old_pk).exists():
                    obj.pk = old_pk
                obj.save_base(raw=True, force_insert=True)
                new_pk = obj.pk
                report["created"] += 1
            for name, pks in (line.get("m2m") or {}).items():
                f = opts.get_field(name)
                target = f.related_model._meta.label_lower
                ids = [remap.get((target, p), p if target not in models_by else None) for p in pks]
                getattr(model._default_manager.get(pk=new_pk), name).set(
                    f.related_model._default_manager.filter(pk__in=[x for x in ids if x is not None]))
    except Exception as e:  # noqa: BLE001 — one refused row never stops the others
        report["refused"].append({"table": t.label, "pk": str(line["pk"]), "reason": str(e)[:200]})
        return None
    remap[(t.label, line["pk"])] = new_pk
    deferred.extend((model, new_pk, attname, label, old) for attname, label, old in later)
    return new_pk


def _outside(f, raw, hint, entity, mode, report, t, line):
    """A link to another app's record: kept if it is visible in the target entity, else found by name/code."""
    rel = f.related_model
    has_entity = any(x.name == "entity" for x in rel._meta.concrete_fields)
    qs = rel._default_manager.all()
    if rel._meta.app_label in CORE_APPS or not has_entity:
        return raw if qs.filter(pk=raw).exists() else None
    if mode == "restore" and qs.filter(pk=raw, entity_id=entity.pk).exists():
        return raw
    if hint:
        found = qs.filter(entity_id=entity.pk, **{hint["field"]: hint["value"]}).values_list("pk", flat=True)[:1]
        if found:
            return found[0]
    report["unlinked"].append({"table": t.label, "pk": str(line["pk"]), "field": f.name,
                               "value": (hint or {}).get("value", str(raw))})
    return None


def _file(archive: Archive, item: dict | None, name: str, report: dict) -> str | None:
    from django.core.files.storage import default_storage
    if not item or item.get("missing") or item.get("part") not in archive.parts:
        report["missing_files"] += 1
        return None
    with zipfile.ZipFile(archive.parts[item["part"]]) as z:
        data = z.read(item["name"])
    if _sha(data) != item["sha256"]:
        raise BackupError(f"Le fichier {name} a été modifié.")
    report["files"] += 1
    if default_storage.exists(name):
        with default_storage.open(name, "rb") as fh:
            if _sha(fh.read()) == item["sha256"]:
                return name
    return default_storage.save(name, ContentFile(data))
