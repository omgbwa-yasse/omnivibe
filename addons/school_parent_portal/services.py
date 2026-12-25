"""School section of the customer portal: one block per child of the signed-in parent (or the pupil)."""
from __future__ import annotations

from django.db.models import Q, Sum

from omni.core.activation import is_enabled
from omni.core.settings import get_setting

NAME = "school_parent_portal"


def _num(v) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",") if v is not None else "—"


def section(contact) -> list[dict]:
    from modules.school.models import AttendanceEntry, Enrollment, Grade, ReportCard, Student
    entity_id = contact.entity_id
    if not (is_enabled(NAME, entity_id) and is_enabled("school", entity_id)):
        return []
    out = []
    students = Student.objects.filter(entity_id=entity_id).filter(Q(guardian=contact) | Q(contact=contact))
    for st in students.select_related("contact"):
        e = (Enrollment.objects.filter(student=st).select_related("school_class", "school_class__year")
             .order_by("-date").first())
        if e is None:
            continue
        rows = []
        cards = ReportCard.objects.filter(enrollment=e, published=True).select_related("term")
        for rc in cards.order_by("-term__order"):
            rank = f" · rang {rc.rank}/{rc.class_size}" if rc.rank else ""
            rows.append({"id": f"rc-{rc.pk}", "title": f"Bulletin {rc.term.name} : {_num(rc.average)}/20{rank}",
                         "ref": rc.appreciation, "status": "Bulletin", "date": rc.term.end_date.isoformat(),
                         "amount": None, "files": []})
        if get_setting(NAME, "show_grades", entity=entity_id):
            n = int(get_setting(NAME, "grades_shown", entity=entity_id))
            grades = (Grade.objects.filter(enrollment=e)
                      .select_related("assessment", "assessment__class_subject__subject")
                      .order_by("-assessment__date")[:n])
            for g in grades:
                a = g.assessment
                score = "absent" if g.absent else f"{_num(g.score)}/{_num(a.max_score)}"
                rows.append({"id": f"g-{g.pk}", "title": f"{a.class_subject.subject} — {a.name} : {score}",
                             "ref": "", "status": "Note", "date": a.date.isoformat(), "amount": None, "files": []})
        year = e.school_class.year
        absences = AttendanceEntry.objects.filter(enrollment=e)
        total = absences.filter(status="absent").aggregate(h=Sum("hours"))["h"] or 0
        for ab in absences.order_by("-date")[:10]:
            rows.append({"id": f"a-{ab.pk}", "title": f"{ab.get_status_display()} — {_num(ab.hours)} h", "ref": "",
                         "status": "Absence", "date": ab.date.isoformat(), "amount": None, "files": []})
        out.append({"module": "school", "kind": "omni_school.enrollment",
                    "title": f"{st.contact.name} · {e.school_class} · {year} · {_num(total)} h d'absence",
                    "rows": rows or [{"id": f"e-{e.pk}", "title": "Rien de nouveau pour l'instant.", "ref": "",
                                      "status": "", "date": None, "amount": None, "files": []}]})
    return out
