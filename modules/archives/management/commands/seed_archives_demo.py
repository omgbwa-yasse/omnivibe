"""Demo data for module 14: rights, a town hall filing plan, scanned mail and a document due for disposal.

    python manage.py seed_archives_demo [--entity NAME]

Run after seed_correspondence_demo. Documents go through the services (file checks, checksum,
journal); scanned mail goes through the add-on correspondence_documents when it is installed.
Idempotent: the plan uses get_or_create; documents are only created when the entity has none.
"""
from __future__ import annotations

import datetime as dt

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity, Grant, Position

from ... import permissions as P
from ...models import Document, FilingNode, RetentionRule
from ...services import archive as svc

RIGHTS = {
    "Secrétaire général": P.ALL,                              # also acts as archivist in the demo
    "Agent du courrier": [P.VIEW, P.ADD, P.CHANGE],
    "Chef du service technique": [P.VIEW, P.ADD],
    "Chef de l'état civil": [P.VIEW, P.ADD],
    "Maire": [P.VIEW, P.VIEW_CONFIDENTIAL],
}
LAW = "Loi n° 2000/010 du 19 décembre 2000 régissant les archives"
# Retention schedule, apart from the plan: code, title, years, final action, legal reference
SCHEDULE = [
    ("R00-CON", "Actes à valeur historique", 0, "keep", f"{LAW}, art. 3"),
    ("R05-DES", "Correspondance courante", 5, "destroy", LAW),
    ("R10-DES", "Pièces comptables", 10, "destroy",
     "Acte uniforme OHADA relatif au droit comptable, art. 24 (conservation dix ans)"),
    ("R10-TRI", "Dossiers administratifs à trier", 10, "review", LAW),
    ("R100-CON", "Registres d'état civil", 100, "keep",
     "Ordonnance n° 81/02 du 29 juin 1981 portant organisation de l'état civil"),
]
# Filing plan: code, title, parent code, rule code (optional: a heading without one follows its parent)
PLAN = [
    ("1", "Administration générale", None, "R10-TRI"),
    ("1.1", "Délibérations du conseil municipal", "1", "R00-CON"),
    ("1.2", "Courrier", "1", "R05-DES"),
    ("2", "Finances", None, "R10-TRI"),
    ("2.1", "Factures et pièces comptables", "2", "R10-DES"),
    ("3", "État civil", None, "R100-CON"),
    ("3.1", "Naissances", "3", None),
    ("4", "Services techniques", None, "R10-TRI"),
]


def demo_pdf(title: str) -> bytes:
    """A small valid one-page PDF with a title line (no external library)."""
    text = title.encode("latin-1", "replace")
    stream = b"BT /F1 18 Tf 72 760 Td (" + text + b") Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{off:010d} 00000 n \n".encode() for off in offsets)
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


class Command(BaseCommand):
    help = "Create archive rights, a filing plan and demo documents."

    def add_arguments(self, parser):
        parser.add_argument("--entity", default="Mairie de Douala 1er")

    @transaction.atomic
    def handle(self, *args, entity: str, **options):
        hall = Entity.objects.filter(name=entity).first()
        if hall is None:
            raise CommandError(f"Entity “{entity}” not found. Run seed_correspondence_demo first.")
        for title, perms in RIGHTS.items():
            for position in Position.objects.filter(unit__entity=hall, title=title):
                for p in perms:
                    Grant.objects.get_or_create(position=position, permission=p, scope="entity", deny=False)

        sg = get_user_model().objects.get(username="sg")
        rules: dict[str, RetentionRule] = {}
        for code, title, years, action, legal in SCHEDULE:
            rule = RetentionRule.objects.filter(entity=hall, code=code).first()
            rules[code] = rule or svc.save_rule(actor=sg, entity_id=hall.id, code=code, title=title,
                                                retention_years=years, final_action=action, legal_reference=legal)
        nodes: dict[str, FilingNode] = {}
        for code, title, parent, rule_code in PLAN:
            node = FilingNode.objects.filter(entity=hall, code=code).first()
            nodes[code] = node or svc.save_node(actor=sg, entity_id=hall.id, code=code, title=title,
                                                parent_id=nodes[parent].id if parent else None,
                                                retention_rule_id=rules[rule_code].id if rule_code else None)

        if Document.objects.filter(entity=hall).exists():
            self.stdout.write("Documents already exist: skipped.")
        else:
            self._documents(hall, sg, nodes)
        self.stdout.write(self.style.SUCCESS(
            f"{hall.name}: {len(nodes)} headings, {Document.objects.filter(entity=hall).count()} documents."))

    def _documents(self, hall, sg, nodes):
        def upload(name: str, title: str) -> SimpleUploadedFile:
            return SimpleUploadedFile(name, demo_pdf(title), content_type="application/pdf")

        svc.file_document(actor=sg, entity_id=hall.id, node_id=nodes["1.1"].id,
                          title="Délibération n° 2026/041 — budget primitif", upload=upload("delib-041.pdf",
                          "Deliberation 2026/041"), document_date=dt.date(2026, 3, 28))
        svc.file_document(actor=sg, entity_id=hall.id, node_id=nodes["2.1"].id, title="Facture ENEO — octobre 2026",
                          upload=upload("facture-eneo.pdf", "Facture ENEO octobre 2026"),
                          document_date=dt.date(2026, 10, 31))
        # An old mail file whose retention has run out: try “Détruire” in Archivage → Sort final.
        old = svc.file_document(actor=sg, entity_id=hall.id, node_id=nodes["1.2"].id,
                                title="Correspondances diverses 2019", upload=upload("courrier-2019.pdf",
                                "Correspondances 2019"), document_date=dt.date(2019, 12, 31))
        svc.close_document(document=old, actor=sg)
        Document.objects.filter(pk=old.pk).update(closed_at=timezone.now() - dt.timedelta(days=6 * 365),
                                                  disposal_due_on=timezone.localdate() - dt.timedelta(days=30))

        if apps.is_installed("addons.correspondence_documents"):
            from addons.correspondence_documents.services import attach_to_mail
            from modules.correspondence.models import Mail
            for mail in Mail.objects.filter(entity=hall, direction="in").order_by("number")[:4]:
                attach_to_mail(mail=mail, actor=sg, node_id=nodes["1.2"].id,
                               upload=upload(f"{mail.number}.pdf", f"Courrier {mail.number}"),
                               title=f"{mail.number} — courrier numérisé")
