from omni.vertical import VResource

from . import services as s
from .models import ClientFile, Discipline, Package, Session
from .workflows import session_flow

M = "paramedical"
disciplines = VResource(model=Discipline, endpoint=f"{M}/disciplines", module=M, label="Disciplines",
                        fields=["id", "entity_id", "code", "name", "session_price", "session_minutes", "order",
                                "is_active"],
                        writable=["code", "name", "session_price", "session_minutes", "order", "is_active"],
                        filters={"code"}, ordering="order")
files = VResource(model=ClientFile, endpoint=f"{M}/files", module=M, label="Dossiers",
                  fields=["id", "entity_id", "contact_id", "discipline_id", "referred_by", "goals", "notes",
                          "opened_on", "closed_on"],
                  writable=["contact_id", "discipline_id", "referred_by", "goals", "notes", "opened_on", "closed_on"],
                  filters={"contact_id", "discipline_id", "closed_on"}, ordering="-opened_on",
                  actions={"balance": s.balance})
packages = VResource(model=Package, endpoint=f"{M}/packages", module=M, label="Forfaits", validate=s.validate_package,
                     fields=["id", "entity_id", "file_id", "sessions", "used", "price", "valid_until", "invoice_id"],
                     writable=["file_id", "sessions", "price", "valid_until"], filters={"file_id"},
                     actions={"bill": s.bill_package})
sessions = VResource(model=Session, endpoint=f"{M}/sessions", module=M, label="Séances", workflow=session_flow,
                     validate=s.validate_session,
                     fields=["id", "entity_id", "file_id", "starts_at", "practitioner_id", "report", "package_id",
                             "invoice_id", "status", "status_reason"],
                     writable=["file_id", "starts_at", "practitioner_id", "report"],
                     filters={"file_id", "practitioner_id", "starts_at"}, ordering="-starts_at")
urlpatterns = disciplines.urls() + files.urls() + packages.urls() + sessions.urls()

from . import dashboard  # noqa: E402,F401

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("paramedical", "sessions", "files")
