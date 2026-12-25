"""PostgreSQL Row-Level Security: entity isolation enforced by the database too (defence in depth).

The application already filters every query by entity (permission engine). With OMNI_RLS=1 on
PostgreSQL, each table holding an `entity_id` also gets a policy, and every request tells the
database which entities the user may reach:

    SELECT set_config('omni.entity_ids', '1,4', false)     -- '*' for installation administrators

A query that forgot its filter then still cannot read or write another entity's rows. When the
setting is empty (migrations, management commands, Celery tasks) every row stays reachable, so
batch jobs keep working; web requests always set it ('0' for anonymous requests).

    python manage.py omni_rls sql       # print the SQL
    python manage.py omni_rls enable    # create function + policies (PostgreSQL only)
    python manage.py omni_rls disable
    python manage.py omni_rls status
"""
from __future__ import annotations

from django.apps import apps
from django.conf import settings
from django.db import connection

FUNCTION = "omni_entity_allowed"
POLICY = "omni_entity_isolation"
SETTING = "omni.entity_ids"


def enabled() -> bool:
    return connection.vendor == "postgresql" and bool(getattr(settings, "OMNI_RLS", False))


def scoped_tables() -> list[tuple[str, str, bool]]:
    """(table, column, nullable) of every concrete model with an entity foreign key."""
    out = []
    for model in apps.get_models():
        if model._meta.proxy or not model._meta.managed:
            continue
        for f in model._meta.concrete_fields:
            related = getattr(f, "related_model", None)
            if f.is_relation and f.name == "entity" and related is not None \
                    and related._meta.label == "omni_core.Entity":
                out.append((model._meta.db_table, str(f.column), bool(f.null)))
    return sorted(set(out))


def function_sql() -> str:
    return (f"CREATE OR REPLACE FUNCTION {FUNCTION}(eid bigint) RETURNS boolean LANGUAGE sql STABLE AS $$ "
            f"SELECT coalesce(current_setting('{SETTING}', true), '') IN ('', '*') "
            f"OR eid = ANY(string_to_array(current_setting('{SETTING}', true), ',')::bigint[]) $$;")


def enable_sql() -> list[str]:
    statements = [function_sql()]
    for table, column, nullable in scoped_tables():
        check = f"({column} IS NULL OR {FUNCTION}({column}))" if nullable else f"{FUNCTION}({column})"
        statements += [
            f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY;',
            f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY;',
            f'DROP POLICY IF EXISTS {POLICY} ON "{table}";',
            f'CREATE POLICY {POLICY} ON "{table}" USING {check} WITH CHECK {check};',
        ]
    return statements


def disable_sql() -> list[str]:
    statements = []
    for table, _column, _nullable in scoped_tables():
        statements += [f'DROP POLICY IF EXISTS {POLICY} ON "{table}";',
                       f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY;',
                       f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY;']
    return statements + [f"DROP FUNCTION IF EXISTS {FUNCTION}(bigint);"]


def value_for(user) -> str:
    """What the database is told about the current user."""
    if not getattr(user, "is_authenticated", False):
        return "0"
    if user.is_superuser:
        return "*"
    from .permissions import accessible_entities
    ids = list(accessible_entities(user).values_list("pk", flat=True))
    return ",".join(str(i) for i in ids) or "0"


def set_for(user) -> None:
    if enabled():
        with connection.cursor() as cur:
            cur.execute("SELECT set_config(%s, %s, false)", [SETTING, value_for(user)])


def reset() -> None:
    if enabled():
        with connection.cursor() as cur:
            cur.execute("SELECT set_config(%s, '', false)", [SETTING])


class RowLevelSecurityMiddleware:
    """Sets omni.entity_ids for the request (token or session user), clears it afterwards."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not enabled():
            return self.get_response(request)
        set_for(_request_user(request))
        try:
            return self.get_response(request)
        finally:
            reset()


def _request_user(request):
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return user
    header = request.headers.get("Authorization", "")
    if header.startswith("Token "):
        from rest_framework.authtoken.models import Token
        token = Token.objects.select_related("user").filter(key=header[6:].strip()).first()
        if token and token.user.is_active:
            return token.user
    from django.contrib.auth.models import AnonymousUser
    return AnonymousUser()
