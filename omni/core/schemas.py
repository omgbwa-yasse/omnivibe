"""One PostgreSQL schema per application.

Tables keep their names; `apply()` moves each application's tables into its schema (`app_<code>`, or the
name set in OMNI_DB_SCHEMAS) with ALTER TABLE … SET SCHEMA (its sequences, indexes, constraints and RLS
policies follow). Every connection gets a `search_path` listing all the schemas, so the ORM, migrations and
the links between applications (foreign keys, transactions) keep working unchanged. A schema can then be
granted to its own role, backed up, restored or moved alone. The core (entities, users, rights, Django's
own tables) stays in `public`.

Runs after each `migrate` (new tables are created in `public`, then moved) and with
`manage.py omni_schemas` (`--dry-run` prints the plan). Without PostgreSQL nothing happens.
"""
from __future__ import annotations

import re

from django.apps import apps
from django.conf import settings
from django.db import connection

PUBLIC = "public"
_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


def enabled(conn=connection) -> bool:
    return conn.vendor == "postgresql" and bool(getattr(settings, "OMNI_DB_SCHEMAS_ENABLED", False))


def app_code(app_label: str) -> str | None:
    """Module code of an application (`omni_sales` → `sales`); None for the core and Django's apps."""
    if not app_label.startswith("omni_") or app_label == "omni_core":
        return None
    return app_label.removeprefix("omni_")


def schema_for(app_label: str) -> str:
    code = app_code(app_label)
    if code is None:
        return PUBLIC
    name = str(getattr(settings, "OMNI_DB_SCHEMAS", {}).get(code) or f"app_{code}").lower()
    if not _NAME.match(name):
        raise ValueError(f"Invalid schema name for {code}: {name!r}")
    return name


def tables() -> dict[str, str]:
    """{table: target schema} of every installed model, many-to-many tables included."""
    out: dict[str, str] = {}
    for model in apps.get_models(include_auto_created=True):
        meta = model._meta
        if meta.proxy or not meta.managed:
            continue
        out[meta.db_table] = schema_for(meta.app_label)
    return out


def schemas() -> list[str]:
    return sorted({s for s in tables().values() if s != PUBLIC})


def search_path() -> str:
    return ", ".join([PUBLIC, *schemas()])


def plan(current: dict[str, str]) -> list[tuple[str, str, str]]:
    """(table, from, to) for the tables not yet in their schema. `current`: {table: schema} in the database."""
    return sorted((t, current[t], target) for t, target in tables().items()
                  if t in current and current[t] != target)


def _current(cursor) -> dict[str, str]:
    cursor.execute("SELECT table_name, table_schema FROM information_schema.tables "
                   "WHERE table_type = 'BASE TABLE' AND table_schema NOT IN ('pg_catalog', 'information_schema')")
    return dict(cursor.fetchall())


def set_search_path(conn=connection) -> None:
    if enabled(conn):
        with conn.cursor() as c:
            c.execute(f"SET search_path TO {search_path()}")


def apply(conn=connection, *, dry_run: bool = False) -> list[tuple[str, str, str]]:
    """Create the schemas and move the tables that are not in theirs; returns the moves."""
    if not enabled(conn):
        return []
    with conn.cursor() as c:
        moves = plan(_current(c))
        if dry_run:
            return moves
        for s in schemas():
            c.execute(f'CREATE SCHEMA IF NOT EXISTS "{s}"')
        for table, src, dst in moves:
            c.execute(f'ALTER TABLE "{src}"."{table}" SET SCHEMA "{dst}"')
        c.execute(f"SET search_path TO {search_path()}")
    return moves


def on_connection(sender, connection, **kwargs) -> None:
    set_search_path(connection)


def on_migrate(sender, **kwargs) -> None:
    # Once per migrate (sent for every app): only for the core's own signal.
    if getattr(sender, "label", "") == "omni_core":
        from django.db import connections
        apply(connections[kwargs.get("using", "default")])
