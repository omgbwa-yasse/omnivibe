"""PostgreSQL Row-Level Security: generated SQL, per-user value, safe no-op elsewhere.

The policies themselves need PostgreSQL; here we check what can be checked on SQLite.
"""
from __future__ import annotations

from io import StringIO

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.management import CommandError, call_command
from django.test import Client

from omni.core import rls
from omni.testing import EntityFactory, PositionFactory, UnitFactory, UserFactory, holder


def test_every_entity_scoped_table_is_covered():
    tables = {t: nullable for t, _c, nullable in rls.scoped_tables()}
    for t in ("omni_correspondence_mail", "omni_contacts_contact", "omni_tasks_task", "omni_archives_document",
              "omni_calendar_event", "omni_products_product", "omni_notifications_notification", "omni_api_webhook"):
        assert t in tables, t
    assert tables["omni_core_auditlog"] is True                 # nullable entity: rows without entity stay visible


def test_enable_sql():
    sql = "\n".join(rls.enable_sql())
    assert "CREATE OR REPLACE FUNCTION omni_entity_allowed" in sql
    assert 'ALTER TABLE "omni_tasks_task" FORCE ROW LEVEL SECURITY;' in sql
    assert 'CREATE POLICY omni_entity_isolation ON "omni_tasks_task" USING omni_entity_allowed(entity_id) ' \
           "WITH CHECK omni_entity_allowed(entity_id);" in sql
    assert "(entity_id IS NULL OR omni_entity_allowed(entity_id))" in sql
    assert 'DROP POLICY IF EXISTS omni_entity_isolation ON "omni_tasks_task";' in "\n".join(rls.disable_sql())


@pytest.mark.django_db
def test_value_told_to_the_database():
    a, b = EntityFactory(), EntityFactory()
    user = holder(PositionFactory(unit=UnitFactory(entity=a)), "tasks.view_task")
    assert rls.value_for(AnonymousUser()) == "0"
    assert rls.value_for(UserFactory(is_superuser=True)) == "*"
    assert rls.value_for(user) == str(a.pk)
    assert rls.value_for(UserFactory()) == "0"
    assert str(b.pk) not in rls.value_for(user).split(",")


@pytest.mark.django_db
def test_commands_and_middleware_on_sqlite(settings):
    out = StringIO()
    call_command("omni_rls", "sql", stdout=out)
    assert "omni_entity_isolation" in out.getvalue()
    with pytest.raises(CommandError, match="PostgreSQL"):
        call_command("omni_rls", "enable")
    settings.OMNI_RLS = True
    assert rls.enabled() is False                                # SQLite: never on
    assert Client().get("/api/v1/modules").status_code == 401    # middleware is a no-op, request still served
