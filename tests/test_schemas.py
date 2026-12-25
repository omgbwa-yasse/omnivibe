"""One PostgreSQL schema per application: mapping, plan and search_path (pure logic, any database)."""
import pytest

from omni.core import schemas


def test_schema_mapping(settings):
    settings.OMNI_DB_SCHEMAS = {"payroll": "rh_paie"}
    assert schemas.schema_for("omni_sales") == "app_sales"
    assert schemas.schema_for("omni_payroll") == "rh_paie"
    assert schemas.schema_for("omni_core") == "public"
    assert schemas.schema_for("auth") == "public"
    settings.OMNI_DB_SCHEMAS = {"sales": "bad name; drop"}
    with pytest.raises(ValueError):
        schemas.schema_for("omni_sales")


def test_plan_and_search_path(settings):
    settings.OMNI_DB_SCHEMAS = {}
    t = schemas.tables()
    sales_table = next(name for name, s in t.items() if s == "app_sales")
    core_table = next(name for name, s in t.items() if s == "public")
    moves = schemas.plan({sales_table: "public", core_table: "public"})
    assert moves == [(sales_table, "public", "app_sales")]
    assert schemas.plan({sales_table: "app_sales"}) == []
    path = schemas.search_path()
    assert path.startswith("public, ") and "app_sales" in path


def test_disabled_without_postgresql():
    assert schemas.apply() == [] or schemas.enabled()
