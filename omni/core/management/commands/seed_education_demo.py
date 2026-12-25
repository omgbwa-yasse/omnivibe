"""Demo data of the education modules (42 École, 43 E-learning, 105 Centre de formation, 106 Université).

Idempotent: does nothing for a module that already has data in the entity. Goes through each module's services,
so numbering, rules and states are the real ones."""
from __future__ import annotations

import datetime as dt
import random

from django.apps import apps
from django.core.management.base import BaseCommand
from django.utils import timezone

from omni.core.models import Entity

FIRST = ["Aïcha", "Brice", "Carine", "Daniel", "Estelle", "Franck", "Grâce", "Hervé", "Inès", "Junior", "Kevin",
         "Larissa", "Marius", "Nadège", "Olivier", "Prisca", "Rodrigue", "Sandrine", "Thierry", "Vanessa"]
LAST = ["Mbarga", "Ngo Bayiha", "Fotso", "Essomba", "Tchoumi", "Ndjock", "Abena", "Kamga", "Owona", "Nkoulou"]


def _contact(entity, name, kind="person"):
    from modules.contacts.models import Contact
    return Contact.objects.filter(entity=entity, name=name).first() or Contact.objects.create(
        entity=entity, kind=kind, name=name)


class Command(BaseCommand):
    help = "Seed the education modules with a realistic dataset (entity 1 by default)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity: int = 1, **opts):
        self.e = Entity.objects.get(pk=entity)
        self.rnd = random.Random(42)
        self.today = timezone.localdate()
        for name in ("school", "elearning", "training_center", "university"):
            if apps.is_installed(f"modules.{name}"):
                getattr(self, name)()

    def _people(self, n, offset=0):
        return [_contact(self.e, f"{FIRST[(i + offset) % len(FIRST)]} {LAST[(i * 3 + offset) % len(LAST)]}")
                for i in range(n)]

    # ── 42 École ──────────────────────────────────────────────────────────────────────────
    def school(self):
        from modules.school import services as s
        from modules.school.models import (
            Assessment,
            AttendanceEntry,
            ClassSubject,
            Level,
            SchoolClass,
            SchoolYear,
            Subject,
            Term,
        )
        if SchoolYear.objects.filter(entity=self.e).exists():
            self.stdout.write("school: data already present, skipped")
            return
        e, y0 = self.e, self.today.year if self.today.month >= 9 else self.today.year - 1
        year = SchoolYear.objects.create(entity=e, name=f"{y0}-{y0 + 1}", start_date=dt.date(y0, 9, 2),
                                         end_date=dt.date(y0 + 1, 6, 30), is_current=True)
        levels = {}
        for i, (code, name) in enumerate([("6e", "Sixième"), ("5e", "Cinquième"), ("4e", "Quatrième")]):
            levels[code] = Level.objects.create(entity=e, code=code, name=name, order=i + 1)
        levels["6e"].next_level, levels["5e"].next_level = levels["5e"], levels["4e"]
        for lv in levels.values():
            lv.save()
        subjects = [Subject.objects.create(entity=e, code=c, name=n) for c, n in
                    [("fr", "Français"), ("maths", "Mathématiques"), ("ang", "Anglais"), ("svt", "SVT"),
                     ("hg", "Histoire-Géographie")]]
        coef = {"fr": 4, "maths": 4, "ang": 3, "svt": 2, "hg": 2}
        t1 = Term.objects.create(entity=e, year=year, name="1er trimestre", order=1, start_date=year.start_date,
                                 end_date=dt.date(y0, 12, 20))
        Term.objects.create(entity=e, year=year, name="2e trimestre", order=2, start_date=dt.date(y0 + 1, 1, 5),
                            end_date=dt.date(y0 + 1, 3, 28))
        teachers = self._people(4, offset=7)
        n = 0
        for code, lv in levels.items():
            cls = SchoolClass.objects.create(entity=e, year=year, level=lv, name=f"{code} A", capacity=40,
                                             main_teacher=teachers[n % 4])
            css = [ClassSubject.objects.create(entity=e, school_class=cls, subject=sub, coefficient=coef[sub.code],
                                               teacher=teachers[i % 4]) for i, sub in enumerate(subjects)]
            enrolls = []
            for person in self._people(12, offset=n * 5):
                st = s.register_student(entity=e, contact=person, birth_date=dt.date(2014 - n, 1 + n * 3, 10),
                                        gender=self.rnd.choice("FM"))
                enrolls.append(s.enroll(student=st, school_class=cls))
            for cs in css:
                for k, label in enumerate(("Devoir 1", "Composition")):
                    a = Assessment.objects.create(entity=e, class_subject=cs, term=t1, name=label,
                                                  date=dt.date(y0, 10 + k, 15), weight=1 + k)
                    s.record_grades(a, scores={x.pk: (None if self.rnd.random() < 0.03
                                                      else round(self.rnd.uniform(6, 18), 1)) for x in enrolls})
            s.compute_report_cards(cls, term=t1, publish=True)
            for x in self.rnd.sample(enrolls, 4):
                AttendanceEntry.objects.create(entity=e, enrollment=x, date=self.today - dt.timedelta(days=3),
                                               status=self.rnd.choice(["absent", "late", "excused"]), hours=2)
            n += 1
        self.stdout.write("school: 3 classes, 36 students, 1st term report cards")

    # ── 43 E-learning ─────────────────────────────────────────────────────────────────────
    def elearning(self):
        from modules.elearning import services as s
        from modules.elearning.models import Assignment, Choice, Course, Lesson, Question, Quiz
        if Course.objects.filter(entity=self.e).exists():
            self.stdout.write("elearning: data already present, skipped")
            return
        e = self.e
        trainer = _contact(e, "Patrick Ewane")
        courses = []
        for code, title, lessons in [
            ("excel-base", "Excel pour les agents municipaux", ["Prise en main", "Formules", "Tableaux croisés"]),
            ("accueil", "Accueil du public et qualité de service", ["Les bases", "Situations difficiles"]),
            ("cyber", "Hygiène numérique et sécurité", ["Mots de passe", "Hameçonnage", "Sauvegardes"]),
        ]:
            c = Course.objects.create(entity=e, code=code, title=title, instructor=trainer, pass_percent=60,
                                      description=f"Formation en ligne : {title.lower()}.")
            for i, t in enumerate(lessons):
                Lesson.objects.create(entity=e, course=c, title=t, order=i + 1, kind="text",
                                      content=f"Contenu de la leçon « {t} ».", duration_minutes=20)
            q = Quiz.objects.create(entity=e, course=c, title=f"Évaluation — {title}", max_attempts=2)
            for k in range(3):
                qu = Question.objects.create(entity=e, quiz=q, text=f"Question {k + 1}", order=k + 1)
                for j in range(3):
                    Choice.objects.create(entity=e, question=qu, text=f"Réponse {j + 1}", is_correct=(j == k % 3))
            Assignment.objects.create(entity=e, course=c, title="Cas pratique", instructions="Rendre un court rapport.",
                                      due_at=timezone.now() + dt.timedelta(days=10))
            s.publish(c)
            courses.append(c)
        for i, person in enumerate(self._people(15, offset=3)):
            for c in courses[: 1 + i % 3]:
                en = s.enroll(course=c, learner=person)
                lessons = list(c.lessons.order_by("order"))
                for les in lessons[: self.rnd.randint(0, len(lessons))]:
                    s.complete_lesson(en, lesson_id=les.pk)
                if self.rnd.random() < 0.6:
                    quiz = c.quizzes.first()
                    ans = {str(q.pk): [self.rnd.choice(list(q.choices.values_list("pk", flat=True)))]
                           for q in quiz.questions.all()}
                    s.submit_quiz(en, quiz_id=quiz.pk, answers=ans)
                if self.rnd.random() < 0.4:
                    s.submit_assignment(en, assignment_id=c.assignments.first().pk, content="Mon rapport.")
        self.stdout.write("elearning: 3 courses, 15 learners")

    # ── 105 Centre de formation ───────────────────────────────────────────────────────────
    def training_center(self):
        from modules.training_center import services as s
        from modules.training_center.models import Trainer, TrainingProgram, TrainingSession
        if TrainingProgram.objects.filter(entity=self.e).exists():
            self.stdout.write("training_center: data already present, skipped")
            return
        e = self.e
        progs = [TrainingProgram.objects.create(entity=e, code=c, title=t, duration_hours=h, price=p,
                                                passing_score=10, objectives=o)
                 for c, t, h, p, o in [
                     ("secouriste", "Sauveteur secouriste du travail", 14, 85000, "Porter les premiers secours."),
                     ("marches", "Passation des marchés publics", 21, 150000, "Maîtriser le code des marchés."),
                     ("archivage", "Gestion des archives courantes", 14, 90000, "Classer et conserver.")]]
        trainer = Trainer.objects.create(entity=e, contact=_contact(e, "Dr Joséphine Atangana"),
                                         specialties="Santé au travail, marchés publics", daily_rate=120000)
        trainer.programs.set(progs)
        people = self._people(20, offset=11)
        t = self.today
        # a closed session (certificates), a running one, an open one with a waiting list
        closed = TrainingSession.objects.create(entity=e, program=progs[0], trainer=trainer, capacity=10,
                                                start_date=t - dt.timedelta(days=30),
                                                end_date=t - dt.timedelta(days=29),
                                                location="Salle des fêtes", state="open")
        regs = [s.register(session=closed, trainee=p) for p in people[:8]]
        s.start(closed)
        for d in (closed.start_date, closed.end_date):
            s.record_attendance(closed, date=d, present_ids=[r.pk for r in regs if self.rnd.random() > 0.1])
        s.close(closed, scores={str(r.pk): round(self.rnd.uniform(8, 17), 1) for r in regs})
        running = TrainingSession.objects.create(entity=e, program=progs[1], trainer=trainer, capacity=12,
                                                 start_date=t - dt.timedelta(days=1), end_date=t + dt.timedelta(days=1),
                                                 location="Hôtel de ville, salle 2", state="open")
        for p in people[8:16]:
            s.register(session=running, trainee=p)
        s.start(running)
        upcoming = TrainingSession.objects.create(entity=e, program=progs[2], trainer=trainer, capacity=6,
                                                  start_date=t + dt.timedelta(days=21),
                                                  end_date=t + dt.timedelta(days=22), location="Archives", state="open")
        for p in people[12:20]:
            s.register(session=upcoming, trainee=p)            # 6 confirmed, 2 on the waiting list
        self.stdout.write("training_center: 3 programs, 3 sessions (closed, running, open)")

    # ── 106 Université ────────────────────────────────────────────────────────────────────
    def university(self):
        from modules.school import services as school
        from modules.university import services as s
        from modules.university.models import ExamSession, Faculty, Program, TeachingUnit
        if Faculty.objects.filter(entity=self.e).exists():
            self.stdout.write("university: data already present, skipped")
            return
        e, y0 = self.e, self.today.year if self.today.month >= 9 else self.today.year - 1
        ay = f"{y0}-{y0 + 1}"
        fac = Faculty.objects.create(entity=e, code="fseg", name="Faculté des sciences économiques et de gestion")
        Faculty.objects.create(entity=e, code="fs", name="Faculté des sciences")
        prog = Program.objects.create(entity=e, faculty=fac, code="l-gestion", name="Licence en gestion",
                                      degree="L", semesters=6, credits_required=180)
        units = [TeachingUnit.objects.create(entity=e, program=prog, code=c, name=n, semester=1, credits=cr,
                                             continuous_weight=40)
                 for c, n, cr in [("GES101", "Introduction à la gestion", 6), ("ECO101", "Microéconomie", 6),
                                  ("CPT101", "Comptabilité générale", 6), ("MAT101", "Mathématiques", 6),
                                  ("ANG101", "Anglais des affaires", 3), ("INF101", "Bureautique", 3)]]
        regs = []
        for person in self._people(18, offset=5):
            st = school.register_student(entity=e, contact=person, gender=self.rnd.choice("FM"))
            reg = s.register(student=st, program=prog, academic_year=ay, level=1)
            s.register_units(reg, unit_ids=[u.pk for u in units])
            regs.append(reg)
        session = ExamSession.objects.create(entity=e, program=prog, academic_year=ay, semester=1,
                                             start_date=dt.date(y0 + 1, 1, 15))
        urs = [ur for r in regs for ur in r.units.all()]
        s.record_marks(session, marks={ur.pk: (None if self.rnd.random() < 0.03 else round(self.rnd.uniform(5, 17), 1))
                                       for ur in urs},
                       continuous={ur.pk: round(self.rnd.uniform(7, 16), 1) for ur in urs})
        s.deliberate(session)
        ExamSession.objects.create(entity=e, program=prog, academic_year=ay, semester=1, kind="resit",
                                   start_date=dt.date(y0 + 1, 3, 1))
        self.stdout.write("university: 1 program, 18 students, 1st semester deliberated, retake planned")
