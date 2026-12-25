"""Templates of module 31, delivered to the document engine (module 121, core). Editable per entity."""
from __future__ import annotations

from django.utils.translation import gettext_lazy as _

CONTRACT = "hr_employment_contract"
CERTIFICATE = "hr_work_certificate"
ATTESTATION = "hr_employment_attestation"

_FIELDS = {"employee.name": "Nom complet", "employee.number": "Matricule", "employee.birth_date": "Date de naissance",
           "employee.birth_place": "Lieu de naissance", "employee.nationality": "Nationalité",
           "employee.address": "Adresse", "contract.number": "N° du contrat", "contract.type": "Type de contrat",
           "contract.starts_on": "Début", "contract.ends_on": "Fin", "contract.job": "Emploi",
           "contract.category": "Catégorie", "contract.step": "Échelon", "contract.salary": "Salaire de base",
           "contract.currency": "Devise", "contract.weekly_hours": "Heures par semaine",
           "contract.probation_end": "Fin de la période d'essai", "contract.place": "Lieu de travail",
           "contract.clauses": "Clauses particulières", "jobs": "Emplois occupés", "hired_on": "Date d'entrée",
           "left_on": "Date de sortie"}
_SAMPLE = {"employee": {"name": "MBARGA Jean", "number": "MAT-00042", "birth_date": "02/03/1990",
                        "birth_place": "Yaoundé", "nationality": "CM", "address": "Bastos, Yaoundé"},
           "contract": {"number": "CT-2026-00017", "type": "Contrat à durée indéterminée", "starts_on": "01/02/2026",
                        "ends_on": "", "job": "Comptable", "category": "5", "step": "A", "salary": "250 000",
                        "currency": "XAF", "weekly_hours": "40", "probation_end": "31/07/2026",
                        "place": "Douala", "clauses": ""},
           "jobs": "Comptable (01/02/2026 – 30/11/2026)", "hired_on": "01/02/2026", "left_on": "30/11/2026"}


def define_templates() -> None:
    from modules.documents.registry import define
    define(CONTRACT, module="hr", name=str(_("Employment contract")),
           subject="{{ contract.type }} — {{ contract.number }}",
           body=("Entre {{ entity.name }}, ci-après « l'employeur », et {{ employee.name }}, né(e) le "
                 "{{ employee.birth_date }} à {{ employee.birth_place }}, de nationalité {{ employee.nationality }}, "
                 "demeurant {{ employee.address }}, ci-après « le travailleur », il est convenu ce qui suit.\n\n"
                 "Article 1 — Engagement. Le travailleur est engagé à compter du {{ contract.starts_on }} "
                 "en qualité de {{ contract.job }}, catégorie {{ contract.category }}, échelon {{ contract.step }}, "
                 "à {{ contract.place }}.\n\n"
                 "Article 2 — Durée. Le contrat prend fin le {{ contract.ends_on }} (vide : durée indéterminée).\n\n"
                 "Article 3 — Période d'essai. Jusqu'au {{ contract.probation_end }}.\n\n"
                 "Article 4 — Rémunération. Salaire de base mensuel : {{ contract.salary }} {{ contract.currency }}.\n\n"
                 "Article 5 — Durée du travail. {{ contract.weekly_hours }} heures par semaine.\n\n"
                 "{{ contract.clauses }}\n\n"
                 "Fait en deux exemplaires.\n\nL'employeur                                  Le travailleur"),
           fields=_FIELDS, sample=_SAMPLE)
    define(CERTIFICATE, module="hr", name=str(_("Work certificate")),
           subject="Certificat de travail — {{ employee.name }}",
           body=("Nous soussignés, {{ entity.name }}, certifions que {{ employee.name }}, matricule "
                 "{{ employee.number }}, a été employé(e) dans notre établissement du {{ hired_on }} au "
                 "{{ left_on }}, en qualité de : {{ jobs }}.\n\n"
                 "Il (elle) nous quitte libre de tout engagement.\n\n"
                 "Fait pour servir et valoir ce que de droit, le {{ today }}."),
           fields=_FIELDS, sample=_SAMPLE)
    define(ATTESTATION, module="hr", name=str(_("Employment attestation")),
           subject="Attestation de travail — {{ employee.name }}",
           body=("Nous soussignés, {{ entity.name }}, attestons que {{ employee.name }}, matricule "
                 "{{ employee.number }}, est employé(e) dans notre établissement depuis le {{ hired_on }} en qualité "
                 "de {{ contract.job }}, sous {{ contract.type }}.\n\n"
                 "Fait pour servir et valoir ce que de droit, le {{ today }}."),
           fields=_FIELDS, sample=_SAMPLE)


def context(employee, contract=None) -> dict:
    """Values of the placeholders for an employee (and a contract)."""
    from .selectors import conditions_on

    def d(v):
        return v.strftime("%d/%m/%Y") if v else ""

    ctx = {"employee": {"name": employee.full_name, "number": employee.number, "birth_date": d(employee.birth_date),
                        "birth_place": employee.birth_place, "nationality": employee.nationality,
                        "address": employee.address},
           "hired_on": d(employee.hired_on), "left_on": d(employee.left_on),
           "jobs": "; ".join(f"{a.job.name if a.job else a.unit.name} ({d(a.starts_on)} – {d(a.ends_on)})"
                             for a in employee.assignments.filter(kind="primary").select_related("job", "unit")
                             .order_by("starts_on"))}
    if contract is not None:
        cond = conditions_on(contract, contract.starts_on)
        ctx["contract"] = {"number": contract.number, "type": contract.contract_type.name,
                           "starts_on": d(contract.starts_on), "ends_on": d(contract.ends_on),
                           "job": contract.job.name, "category": cond["category"], "step": cond["step"],
                           "salary": f"{cond['base_salary']:,.0f}".replace(",", " "), "currency": contract.currency,
                           "weekly_hours": str(cond["weekly_hours"]).rstrip("0").rstrip("."),
                           "probation_end": d(contract.probation_end), "place": contract.work_location,
                           "clauses": contract.clauses}
    return ctx
