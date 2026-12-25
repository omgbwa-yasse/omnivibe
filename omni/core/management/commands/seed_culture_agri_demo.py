"""Demo data of the culture and agriculture modules (71 Bibliothèque, 72 Musée, 136 Archives historiques,
82 Exploitation agricole,
83 Élevage, 84 Pêche et aquaculture, 85 Mines et carrières).

Idempotent: a module that already has data in the entity is skipped. Records go through each module's
registered resource (validation, numbering) and its workflows, so rules and states are the real ones."""

from __future__ import annotations

import datetime as dt
import random
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from omni.core.models import Entity
from omni.vertical import REGISTRY, assign_number

from .seed_education_demo import FIRST, LAST, _contact


class Command(BaseCommand):
    help = "Seed library, museum, farming, livestock, fishery and mining with realistic data (entity 1)."

    def add_arguments(self, parser):
        parser.add_argument("--entity", type=int, default=1)

    def handle(self, *args, entity: int = 1, **opts):
        self.e = Entity.objects.get(pk=entity)
        self.u = get_user_model().objects.filter(is_superuser=True).order_by("pk").first()
        self.rnd = random.Random(7)
        self.today = timezone.localdate()
        for name in ("library", "museum", "historical_archives", "farming", "livestock", "fishery", "mining"):
            if apps.is_installed(f"modules.{name}"):
                with transaction.atomic():  # all or nothing per module; numbering needs it too
                    getattr(self, name)()
        if apps.is_installed("addons.historical_archives_portal"):
            with transaction.atomic():
                self.historical_archives_portal()

    # ── helpers ───────────────────────────────────────────────────────────────────────────
    def _res(self, module, model):
        return next(r for r in REGISTRY[module] if r.model is model)

    def mk(self, module, model, **kw):
        """Create like the API does: business validation, then numbering, then save."""
        res = self._res(module, model)
        o = model(entity=self.e, created_by=self.u, **kw)
        if res.validate:
            res.validate(o)
        if res.numbering:
            df = res.numbering.get("date_field")
            assign_number(
                o,
                module=module,
                setting=res.numbering["setting"],
                name=res.numbering["name"],
                on=getattr(o, df) if df else None,
                number_field=res.numbering.get("field", "number"),
            )
        o.save()
        return o

    def act(self, module, obj, action, **data):
        return self._res(module, type(obj)).workflow.run(obj, action, actor=self.u, data=data)

    def call(self, module, obj, action, **data):
        return self._res(module, type(obj)).actions[action](obj, self.u, data)

    def ago(self, days):
        return self.today - dt.timedelta(days=days)

    def skip(self, name, model):
        if model.objects.filter(entity=self.e).exists():
            self.stdout.write(f"{name}: data already present, skipped")
            return True
        return False

    def defaults(self, name):
        __import__(f"modules.{name}.defaults", fromlist=["install"]).install(self.e)

    def people(self, n, offset=0):
        return [
            _contact(self.e, f"{FIRST[(i + offset) % len(FIRST)]} {LAST[(i * 3 + offset) % len(LAST)]}")
            for i in range(n)
        ]

    # ── 71 Bibliothèque ───────────────────────────────────────────────────────────────────
    def library(self):
        from modules.library import services as s
        from modules.library.models import Item, ItemType, Patron, PatronCategory, Record

        if self.skip("library", Record):
            return
        self.defaults("library")
        books = [
            ("L'Aventure ambiguë", "Kane, Cheikh Hamidou", "1961"),
            ("Une vie de boy", "Oyono, Ferdinand", "1956"),
            ("Ville cruelle", "Beti, Mongo", "1954"),
            ("Le Vieux Nègre et la médaille", "Oyono, Ferdinand", "1956"),
            ("Les Soleils des indépendances", "Kourouma, Ahmadou", "1968"),
            ("Sous l'orage", "Badian, Seydou", "1957"),
            ("L'Enfant noir", "Laye, Camara", "1953"),
            ("Les Bouts de bois de Dieu", "Sembène, Ousmane", "1960"),
            ("Le Pauvre Christ de Bomba", "Beti, Mongo", "1956"),
            ("Allah n'est pas obligé", "Kourouma, Ahmadou", "2000"),
            ("Contes d'Amadou Koumba", "Diop, Birago", "1947"),
            ("Trois prétendants… un mari", "Oyono-Mbia, Guillaume", "1964"),
        ]
        itype = ItemType.objects.filter(entity=self.e, loanable=True).first() or self.mk(
            "library", ItemType, code="book", name="Livre", loan_days=21
        )
        items = []
        for n, (title, author, year) in enumerate(books, 1):
            rec = self.mk(
                "library",
                Record,
                marc={
                    "leader": "",
                    "fields": [
                        {"tag": "100", "ind1": "1", "ind2": " ", "subfields": [["a", author]]},
                        {"tag": "245", "ind1": "1", "ind2": "0", "subfields": [["a", title]]},
                        {"tag": "264", "ind1": " ", "ind2": "1", "subfields": [["c", year]]},
                        {"tag": "650", "ind1": " ", "ind2": "4", "subfields": [["a", "Littérature africaine"]]},
                    ],
                },
            )
            for c in range(2):
                items.append(
                    self.mk(
                        "library",
                        Item,
                        record=rec,
                        barcode=f"BIB{n:04d}{c}",
                        item_type=itype,
                        call_number=f"843 {author[:3].upper()}",
                        price=Decimal("8000"),
                        acquired_on=self.ago(400),
                    )
                )
        cat = PatronCategory.objects.filter(entity=self.e).first() or self.mk(
            "library", PatronCategory, code="adult", name="Adulte"
        )
        patrons = [
            self.mk(
                "library",
                Patron,
                contact=c,
                card_number=f"LEC{i:04d}",
                category=cat,
                expires_on=self.today + dt.timedelta(days=200),
            )
            for i, c in enumerate(self.people(10, 3), 1)
        ]
        for i, it in enumerate(items[:14]):
            loan = s.checkout(item=it, patron=patrons[i % len(patrons)], actor=self.u, on=self.ago(5 + i * 2))
            if i % 3 == 0:
                s.checkin(item=it, actor=self.u, on=loan.due_on - dt.timedelta(days=2))
        self.stdout.write(f"library: {len(books)} notices, {len(items)} exemplaires, {len(patrons)} lecteurs")

    # ── 72 Musée ──────────────────────────────────────────────────────────────────────────
    def museum(self):
        from modules.museum.models import ConditionCheck, Entry, Exhibition, Location, MuseumObject, ObjectName

        if self.skip("museum", MuseumObject):
            return
        self.defaults("museum")
        store = self.mk(
            "museum", Location, code="RES", name="Réserve principale", kind="storage", climate_controlled=True
        )
        hall = self.mk("museum", Location, code="S1", name="Salle des royaumes", kind="display")
        names = list(ObjectName.objects.filter(entity=self.e)[:5]) or [
            self.mk("museum", ObjectName, code="masque", name="Masque")
        ]
        donor = _contact(self.e, "Fondation Ngondo", kind="company")
        entry = self.mk(
            "museum",
            Entry,
            depositor=donor,
            date=self.ago(300),
            reason="acquisition",
            description="Don de la Fondation Ngondo : objets des chefferies de l'Ouest",
        )
        objs = [
            ("Masque-heaume Bamiléké", "Bamiléké, Grassfields", "XIXe siècle", "Bois, pigments"),
            ("Trône perlé", "Bamoun", "début XXe siècle", "Bois, perles de verre, cauris"),
            ("Tambour à fente", "Bassa", "XXe siècle", "Bois sculpté"),
            ("Pipe cérémonielle", "Bamoun", "XIXe siècle", "Laiton, fonte à la cire perdue"),
            ("Statuette d'ancêtre", "Fang", "XIXe siècle", "Bois, patine"),
            ("Tissu ndop", "Grassfields", "XXe siècle", "Coton teint à l'indigo"),
            ("Calebasse perlée", "Bamiléké", "XXe siècle", "Calebasse, perles"),
            ("Cloche double", "Bamiléké", "XIXe siècle", "Fer forgé"),
        ]
        made = []
        for i, (title, maker, date, mat) in enumerate(objs):
            o = self.mk(
                "museum",
                MuseumObject,
                entry=entry,
                object_name=names[i % len(names)],
                title=title,
                maker=maker,
                production_date=date,
                materials=mat,
                acquisition_method="gift",
                acquired_on=self.ago(280),
                provenance="Collection de la chefferie, don documenté en 2025",
                legal_title_checked=True,
                insured_value=Decimal(1_500_000 + i * 250_000),
                published=i < 6,
            )
            o = self.act("museum", o, "accession")
            self.call("museum", o, "move", location_id=(hall if i < 5 else store).pk, reason="Installation")
            self.mk(
                "museum",
                ConditionCheck,
                obj=o,
                date=self.ago(30 + i),
                condition=["good", "good", "fair", "good", "poor", "fair", "good", "critical"][i],
                treatment_needed=i in (4, 7),
            )
            made.append(o)
        expo = self.mk(
            "museum",
            Exhibition,
            title="Royaumes des Grassfields",
            start=self.ago(60),
            end=self.today + dt.timedelta(days=120),
            location=hall,
            curator="Dr Estelle Abena",
        )
        expo.objects_list.set(made[:5])
        self.stdout.write(f"museum: {len(made)} objets inventoriés, 1 exposition")

    # ── 136 Archives historiques ─────────────────────────────────────────────────────────
    def historical_archives(self):
        from modules.historical_archives import models as h
        from modules.historical_archives import services as s

        M = "historical_archives"
        if self.skip(M, h.DescriptionUnit):
            return
        self.defaults(M)
        ref = {m.__name__: {o.code: o for o in m.objects.filter(entity=self.e)}
               for m in (h.DescriptionLevel, h.MediumType, h.AccessRule, h.ContainerType, h.ReaderCategory,
                         h.TreatmentType, h.ReproductionType, h.IndexTerm)}
        lv, med, acc, ct = ref["DescriptionLevel"], ref["MediumType"], ref["AccessRule"], ref["ContainerType"]

        # Magasins
        bat = self.mk(M, h.Building, code="DEP", name="Dépôt d'archives de Bonanjo", address="Rue Joss, Douala")
        mag1 = self.mk(M, h.Room, code="MAG1", name="Magasin papier", building=bat, kind="store",
                       temperature_target=Decimal("18"), humidity_target=50)
        mag2 = self.mk(M, h.Room, code="MAG2", name="Magasin audiovisuel", building=bat, kind="store",
                       temperature_target=Decimal("12"), humidity_target=35)
        self.mk(M, h.Room, code="SL", name="Salle de lecture", building=bat, kind="reading")
        self.mk(M, h.Room, code="ATL", name="Atelier de restauration", building=bat, kind="workshop")
        shelves = [self.mk(M, h.Shelf, code=f"R{i}", name=f"Rayonnage {i}", room=mag1 if i < 4 else mag2,
                           bays=4, shelves_per_bay=6, length_m=Decimal("24")) for i in range(1, 6)]
        for room, base_t, base_h in ((mag1, 18, 50), (mag2, 12, 35)):
            for d in range(14):
                r = h.EnvironmentReading(entity=self.e, room=room, created_by=self.u,
                                         measured_at=timezone.now() - dt.timedelta(days=d),
                                         temperature=Decimal(str(base_t + self.rnd.choice([-1, 0, 0, 1, 1.5]) +
                                                                 (6 if d == 3 and room == mag1 else 0))),
                                         humidity=base_h + self.rnd.randint(-3, 4))
                s.validate_reading(r)
                r.save()

        # Producteurs
        mairie = self.mk(M, h.Creator, identifier="CM-DLA1", kind="corporate", name="Commune de Douala 1er",
                         dates_of_existence="1987-", legal_status="Collectivité territoriale décentralisée",
                         history="Créée en 1987 lors du découpage de la ville de Douala en communes "
                                 "d'arrondissement ; siège à Bonanjo.")
        prefecture = self.mk(M, h.Creator, identifier="CM-PREF-WOURI", kind="corporate",
                             name="Préfecture du Wouri", dates_of_existence="1960-",
                             history="Administration préfectorale du département du Wouri.")
        famille = self.mk(M, h.Creator, identifier="CM-FAM-EKWALLA", kind="family", name="Famille Ekwalla",
                          dates_of_existence="1890-2010", history="Famille de commerçants de Deido.")
        radio = self.mk(M, h.Creator, identifier="CM-RADIO-LIT", kind="corporate", name="Radio Littoral",
                        dates_of_existence="1975-2005")
        self.mk(M, h.CreatorRelation, creator=mairie, related=prefecture, kind="hierarchical",
                description="Tutelle administrative")

        # Entrées
        acc_rows = [
            ("transfer", "Versement du secrétariat général", mairie, 420, "12.50", 0, True, None),
            ("donation", "Papiers de la famille Ekwalla", famille, 1500, "3.20", 0, True, None),
            ("deposit", "Fonds audiovisuel de Radio Littoral", radio, 900, "6.00", 0, True, 3650),
            ("purchase", "Cartes postales anciennes de Douala", None, 60, "0.30", 450000, True, None),
            ("transfer", "Versement des services techniques", mairie, 200, "8.00", 0, False, None),
        ]
        accessions = []
        for method, title, creator, days, ml, price, signed, dep in acc_rows:
            a = self.mk(M, h.Accession, method=method, date=self.ago(days), title=title, creator=creator,
                        source=_contact(self.e, creator.name if creator else "Librairie Tam-Tam", "company"),
                        extent_linear_m=Decimal(ml), price=Decimal(price), agreement_signed=signed,
                        deposit_until=self.ago(-dep) if dep else None, date_range="1950-2005")
            accessions.append(self.act(M, a, "receive"))

        def unit(code, title, level, parent=None, **kw):
            return self.mk(M, h.DescriptionUnit, reference_code=code, title=title, level=lv[level],
                           parent=parent, description_date=self.today, **kw)

        # Fonds de la commune
        f1 = unit("1D", "Commune de Douala 1er", "fonds", creator=mairie, accession=accessions[0],
                  date_text="1987-2015", date_start=dt.date(1987, 1, 1), date_end=dt.date(2015, 12, 31),
                  extent="12,5 ml ; 340 boîtes ; 2 CD-R", access_rule=acc["open"], language="français",
                  admin_history=mairie.history,
                  scope_content="Délibérations du conseil, état civil, urbanisme, marchés, personnel.",
                  arrangement="Classement par fonction, puis chronologique.")
        series = [
            ("1D1", "Délibérations du conseil municipal", "g25", "minutes"),
            ("1D2", "État civil", "g75", "administration"),
            ("1D3", "Urbanisme et permis de bâtir", "g25", "land"),
            ("1D4", "Personnel communal", "g50", "administration"),
        ]
        boxes, carriers, files = [], [], []
        n = 0
        for code, title, rule, term in series:
            se = unit(code, title, "series", f1, access_rule=acc[rule], date_start=dt.date(1987, 1, 1),
                      date_end=dt.date(2015, 12, 31), date_text="1987-2015")
            self.call(M, se, "add_terms", terms=term)
            for y in range(1988, 2015, 4):
                n += 1
                box = self.mk(M, h.Container, code=f"B{n:04d}", barcode=f"DLA1{n:06d}",
                              container_type=ct["box10"], shelf=shelves[n % 3], bay=1 + n % 4,
                              level=1 + n % 6, position=1 + n % 10, accession=accessions[0])
                d = unit(f"{code}/{y}", f"{title} — {y}", "file", se, date_start=dt.date(y, 1, 1),
                         date_end=dt.date(y, 12, 31), date_text=str(y), container=box,
                         personal_data=code in ("1D2", "1D4"))
                boxes.append(box)
                carriers.append(self.mk(M, h.Carrier, unit=d, medium_type=med["register" if code != "1D3"
                                                                                else "map"],
                                        label=f"{title} {y}", container=box, made_year=y,
                                        condition=self.rnd.choice(["good", "good", "fair", "poor"])))
        # Fonds Ekwalla : papiers, photos
        f2 = unit("2J", "Fonds de la famille Ekwalla", "fonds", creator=famille, accession=accessions[1],
                  date_text="1895-2008", date_start=dt.date(1895, 1, 1), date_end=dt.date(2008, 12, 31),
                  extent="3,2 ml ; 180 photographies ; 4 négatifs sur verre", access_rule=acc["g50"],
                  scope_content="Correspondance commerciale, actes fonciers, photographies de Deido.")
        for code, title, medium, start in (("2J1", "Correspondance commerciale", "paper", 1895),
                                           ("2J2", "Actes fonciers", "parchment", 1910),
                                           ("2J3", "Photographies", "glass_neg", 1920)):
            se = unit(code, title, "series", f2, date_start=dt.date(start, 1, 1), date_end=dt.date(2008, 1, 1),
                      date_text=f"{start}-2008")
            carriers.append(self.mk(M, h.Carrier, unit=se, medium_type=med[medium], quantity=self.rnd.randint(4, 40),
                                    container=boxes[0] if medium != "paper" else None, made_year=start,
                                    condition="critical" if medium == "glass_neg" else "fair"))
        # Fonds Radio Littoral : supports audiovisuels et numériques
        f3 = unit("3AV", "Fonds de Radio Littoral", "fonds", creator=radio, accession=accessions[2],
                  date_text="1975-2005", date_start=dt.date(1975, 1, 1), date_end=dt.date(2005, 12, 31),
                  extent="420 bandes, 160 cassettes, 85 CD, 30 DVD, 12 disquettes", access_rule=acc["g25"])
        av_box = self.mk(M, h.Container, code="AV0001", container_type=ct["tape_can"], shelf=shelves[3])
        cd_box = self.mk(M, h.Container, code="AV0002", container_type=ct["cd_box"], shelf=shelves[4])
        av = [("reel_audio", "Journal parlé", 1978), ("cassette", "Émissions musicales", 1986),
              ("vhs", "Reportages télévisés", 1992), ("umatic", "Archives de reportage", 1984),
              ("cd_r", "Compilations d'émissions", 1999), ("cd_audio", "Musique makossa", 1996),
              ("dvd_r", "Documentaires", 2003), ("floppy35", "Grilles des programmes", 1995),
              ("lto", "Sauvegardes de la régie", 2004), ("vinyl", "Disques de la discothèque", 1976)]
        se_av = unit("3AV1", "Production et diffusion", "series", f3, date_start=dt.date(1975, 1, 1),
                     date_end=dt.date(2005, 12, 31), date_text="1975-2005")
        for i, (mcode, title, year) in enumerate(av):
            d = unit(f"3AV1/{i + 1}", f"{title} ({year})", "file", se_av, date_start=dt.date(year, 1, 1),
                     date_end=dt.date(year, 12, 31), date_text=str(year))
            carriers.append(self.mk(M, h.Carrier, unit=d, medium_type=med[mcode], label=title, made_year=year,
                                    quantity=self.rnd.randint(2, 30), brand="",
                                    container=cd_box if mcode.startswith(("cd", "dvd", "floppy")) else av_box,
                                    condition="poor" if mcode in ("reel_audio", "umatic") else "good"))
        # Extractions réalisées et échecs
        extracted = [c for c in carriers if c.extraction == "todo"]
        for c in extracted[:4]:
            s.add_digital_object(unit=c.unit, filename=f"{c.unit.reference_code.replace('/', '_')}.wav",
                                 content=f"Extraction {c.label}".encode(), mime_type="audio/x-wav",
                                 actor=self.u, origin="extraction", carrier=c)
        for c in extracted[4:6]:
            s.extraction_failed(c, self.u, {"final": c.medium_type.code == "floppy35"})
        h.MediumType.objects.filter(entity=self.e, code__in=["umatic", "floppy525"]).update(reader_available=False)
        # Fichiers natifs numériques
        for code in ("1D1/2012", "1D3/2012"):
            u = h.DescriptionUnit.objects.get(entity=self.e, reference_code=code)
            files.append(s.add_digital_object(unit=u, filename=f"{code.replace('/', '_')}.pdf",
                                              content=f"%PDF {u.title}".encode(), mime_type="application/pdf",
                                              actor=self.u))
        # Validation et publication
        for root in (f1, f2, f3):
            self.act(M, root, "validate")
            self.act(M, root, "publish")
        for se in h.DescriptionUnit.objects.filter(entity=self.e, parent=f1):
            self.act(M, se, "validate")
            if se.reference_code in ("1D1", "1D3"):
                self.act(M, se, "publish")
        a = h.Accession.objects.get(pk=accessions[0].pk)
        self.act(M, a, "process")

        # Bordereau en cours
        slip = s.new_slip(entity_id=self.e.pk, service="Service des marchés publics", actor=self.u,
                          creator=mairie, parent_unit=f1)
        for y in (2016, 2017, 2018):
            s.add_slip_line(slip, title=f"Dossiers de marchés {y}", date_range=str(y), quantity=3,
                            box_ref=f"MP-{y}", date_end=dt.date(y, 12, 31))
        self.act(M, slip, "receive")

        # Conservation
        crit = next(c for c in carriers if c.condition == "critical")
        rep = self.mk(M, h.ConditionReport, carrier=crit, date=self.ago(20), condition="critical",
                      damage="Plaques fêlées, émulsion qui se décolle", surveyor="Atelier de restauration",
                      recommendation="Reconditionnement en pochettes 4 rabats, numérisation prioritaire")
        t = self.mk(M, h.Treatment, carrier=crit, treatment_type=ref["TreatmentType"]["rehousing"], report=rep,
                    conservator="Atelier de restauration", cost=Decimal("85000"), condition_after="poor")
        self.act(M, t, "start")
        for c in [c for c in carriers if c.condition == "poor"][:3]:
            self.mk(M, h.ConditionReport, carrier=c, date=self.ago(10), condition="poor",
                    damage="Acidité, déchirures en marge", priority="medium",
                    recommendation="Désacidification puis restauration")

        # Salle de lecture
        readers = []
        for i, p in enumerate(self.people(8, offset=40)):
            cat = ["researcher", "student", "genealogist", "researcher", "public", "student", "administration",
                   "genealogist"][i]
            readers.append(self.mk(M, h.Reader, contact=p, category=ref["ReaderCategory"][cat],
                                   id_document=f"CNI {100000000 + i * 7919}", rules_accepted=True,
                                   research_topic=["Urbanisme colonial de Douala", "Histoire de Deido",
                                                   "Généalogie familiale", "Presse et radio au Cameroun",
                                                   "", "Mémoire de master", "Contentieux foncier",
                                                   "Généalogie familiale"][i], valid_until=None))
        open_units = list(h.DescriptionUnit.objects.filter(entity=self.e, reference_code__startswith="1D1/",
                                                              date_end__year__lte=2000))
        for i, u in enumerate(open_units[:6]):
            q = self.mk(M, h.ReadingRequest, reader=readers[i % 4], unit=u, wanted_on=self.ago(i * 3),
                        carrier=u.carriers.first())
            q = self.act(M, q, "approve")
            q = self.act(M, q, "deliver")
            if i > 0:
                self.act(M, q, "receive_back")
        closed = h.DescriptionUnit.objects.filter(entity=self.e, reference_code__startswith="1D2/").last()
        q = self.mk(M, h.ReadingRequest, reader=readers[2], unit=closed, wanted_on=self.today, derogation=True,
                    derogation_ref="Autorisation du maire n° 2026/031")
        self.act(M, q, "approve")
        self.mk(M, h.ReadingRequest, reader=readers[1], unit=open_units[-1], wanted_on=self.today)
        self.mk(M, h.ReproductionOrder, reader=readers[0], unit=open_units[0],
                reproduction_type=ref["ReproductionType"]["scan"], pages=24, purpose="Thèse")

        # Prêt, chariot, tri
        poster = self.mk(M, h.Carrier, unit=f2, medium_type=med["poster"], label="Affiche de la foire de 1958",
                         made_year=1958, condition="good")
        loan = self.mk(M, h.ExhibitionLoan, borrower=_contact(self.e, "Musée maritime de Douala", "company"),
                       purpose="Exposition « Douala, ville portuaire »", start=self.ago(-15), end=self.ago(-75),
                       insured_value=Decimal("2500000"), agreement_signed=True)
        self.mk(M, h.LoanItem, loan=loan, carrier=poster)
        self.act(M, loan, "approve")
        cart = self.mk(M, h.Cart, name="Récolement rayonnage R1", owner=self.u, is_public=True)
        self.call(M, cart, "add", container_ids=",".join(str(b.pk) for b in boxes[:6]))
        w = self.mk(M, h.Weeding, accession=accessions[4], description="Doubles de bulletins de paie 2001-2005",
                    extent_linear_m=Decimal("0.80"), justification="Doubles ; originaux conservés en série 1D4",
                    visa_authority="Directeur des Archives nationales", visa_reference="DAN/2026/112")
        self.act(M, w, "approve")
        self.stdout.write(f"historical_archives: {h.DescriptionUnit.objects.filter(entity=self.e).count()} unités, "
                          f"{len(carriers)} supports, {len(boxes) + 2} contenants, {len(readers)} lecteurs")

    # ── 136 add-on Portail ────────────────────────────────────────────────────────────────
    def historical_archives_portal(self):
        from addons.historical_archives_portal import services as ps
        from addons.historical_archives_portal.defaults import install
        from addons.historical_archives_portal.models import FeaturedUnit, NewsItem, PortalAccount, PortalPage
        from addons.historical_archives_portal.workflows import account_flow, request_flow
        from modules.historical_archives.models import DescriptionUnit
        from omni.core.settings import set_setting

        M = "historical_archives_portal"
        if self.skip(M, PortalAccount) or not DescriptionUnit.objects.filter(entity=self.e).exists():
            return
        install(self.e)
        for key, value in (("portal.enabled", True), ("portal.title", "Archives municipales de Douala 1er")):
            set_setting("historical_archives", key, value, actor=self.u, target_id=self.e.pk)
        PortalPage.objects.filter(entity=self.e).update(published=True)
        from modules.historical_archives import services as ha
        DescriptionUnit.objects.filter(entity=self.e, pk__in=[
            u.pk for u in DescriptionUnit.objects.filter(entity=self.e, status__in=("draft", "validated"))
            if ha.is_open(u)
        ]).update(status="published")
        for days, title, body in (
            (3, "Ouverture du fonds de Radio Littoral",
             "Les inventaires des émissions de Radio Littoral (1975-2005) sont en ligne ; les enregistrements "
             "numérisés s'écoutent en salle de lecture."),
            (20, "Fermeture annuelle", "La salle de lecture sera fermée du 24 décembre au 2 janvier."),
            (45, "Journées du patrimoine", "Visite des magasins et atelier de restauration le samedi 20 septembre."),
        ):
            NewsItem.objects.create(entity=self.e, title=title, body=body, published_on=self.ago(days),
                                    created_by=self.u)
        for i, (code, caption) in enumerate((("1D1", "Trente ans de délibérations du conseil municipal"),
                                             ("2J", "Un siècle de commerce à Deido"),
                                             ("3AV", "La mémoire sonore de Radio Littoral"))):
            u = DescriptionUnit.objects.filter(entity=self.e, reference_code=code).first()
            if u:
                FeaturedUnit.objects.create(entity=self.e, unit=u, caption=caption, order=i, created_by=self.u)
        accounts = []
        for i, (name, cat, topic) in enumerate((
                ("Clarisse Ngo Mbock", "researcher", "Urbanisme de Bonanjo"),
                ("Hervé Kotto", "student", "Mémoire sur la presse radiophonique"),
                ("Jeanne Ekwalla", "genealogist", "Histoire de la famille Ekwalla"),
                ("Didier Essomba", "researcher", "Contentieux fonciers"))):
            acc = ps.register(self.e.pk, {"email": f"lecteur{i + 1}@example.org", "password": "demo-portail-2026",
                                          "full_name": name, "category": cat, "research_topic": topic,
                                          "rules_accepted": True})
            if i < 2:
                acc = account_flow.run(acc, "activate", actor=self.u, data={"id_document": f"CNI 2026{i:05d}"})
            elif i == 2:
                acc = account_flow.run(acc, "validate", actor=self.u)
            accounts.append(acc)
        open_units = list(ps.visible(self.e.pk).order_by("-level__order")[:3])
        for j, u in enumerate(open_units):
            r = ps.submit(accounts[j % 2], {"unit_id": u.pk, "wanted_on": str(self.ago(-(j + 2)))})
            if j == 0:
                request_flow.run(r, "accept", actor=self.u)
        if open_units:
            ps.submit(accounts[0], {"kind": "reproduction", "unit_id": open_units[0].pk, "reproduction_type": "scan",
                                    "pages": 12, "reason": "Illustration d'un article"})
        for q in ("Bonanjo", "makossa", "permis de bâtir", "chemin de fer", "Deido", "état civil 1950"):
            ps.search(self.e.pk, {"q": q})
        self.stdout.write(f"{M}: portail ouvert sur /portal/{self.e.pk}, {len(accounts)} comptes lecteurs")

    # ── 82 Exploitation agricole ──────────────────────────────────────────────────────────
    def farming(self):
        from modules.farming.models import Crop, CropCycle, Operation, OperationType, Plot, Season

        if self.skip("farming", Plot):
            return
        self.defaults("farming")
        y = self.today.year
        past = self.mk(
            "farming",
            Season,
            code=f"{y - 1}A",
            name=f"Grande saison {y - 1}",
            start=dt.date(y - 1, 3, 1),
            end=dt.date(y - 1, 7, 31),
        )
        cur = self.mk(
            "farming",
            Season,
            code=f"{y}B",
            name=f"Petite saison {y}",
            start=self.ago(120),
            end=self.today + dt.timedelta(days=60),
        )
        crops = {c.code: c for c in Crop.objects.filter(entity=self.e)}
        pick = [
            crops.get(k) for k in ("maize", "mais", "cassava", "manioc", "groundnut", "arachide", "tomato", "tomate")
        ]
        pick = list({c.family: c for c in pick if c}.values()) or list(crops.values())[:4]
        pick = pick if len(pick) > 1 else list({c.family: c for c in crops.values()}.values())[:4]
        ops = {t.kind: t for t in OperationType.objects.filter(entity=self.e)}
        plots = [
            self.mk("farming", Plot, code=f"P{i}", name=n, area_ha=Decimal(a), soil=sl, tenure=t)
            for i, (n, a, sl, t) in enumerate(
                [
                    ("Bas-fond Nord", "2.5", "Argileux", "owned"),
                    ("Colline Est", "4", "Ferralitique", "owned"),
                    ("Parcelle du marché", "1.2", "Sableux", "rented"),
                    ("Champ familial", "3", "Ferralitique", "customary"),
                ],
                1,
            )
        ]
        n = 0
        for i, p in enumerate(plots):
            for k, (season, done) in enumerate(((past, True), (cur, False))):
                crop = pick[(i + k) % len(pick)]  # RG02 rotation: another family next season
                c = self.mk(
                    "farming",
                    CropCycle,
                    plot=p,
                    season=season,
                    crop=crop,
                    area_ha=p.area_ha,
                    expected_yield=Decimal("2500"),
                )
                c = self.act("farming", c, "sow")
                if ops.get("weeding"):
                    self.mk(
                        "farming",
                        Operation,
                        cycle=c,
                        type=ops["weeding"],
                        date=season.start + dt.timedelta(days=30),
                        labour_hours=Decimal("16"),
                        labour_cost=Decimal("24000"),
                    )
                if done:
                    self.call(
                        "farming",
                        c,
                        "harvest",
                        date=(season.end - dt.timedelta(days=5)).isoformat(),
                        quantity=str(int(p.area_ha * self.rnd.randint(1800, 2900))),
                        grade="A",
                    )
                    self.act("farming", c, "close_harvest")
                n += 1
        self.stdout.write(f"farming: {len(plots)} parcelles, {n} cycles de culture")

    # ── 83 Élevage ────────────────────────────────────────────────────────────────────────
    def livestock(self):
        from modules.livestock.models import Animal, Batch, Breeding, Species, Weighing

        if self.skip("livestock", Animal):
            return
        self.defaults("livestock")
        sp = {s.managed_as: s for s in Species.objects.filter(entity=self.e).order_by("-gestation_days")}
        cattle = (
            Species.objects.filter(entity=self.e, managed_as="animal", gestation_days__gte=250).first() or sp["animal"]
        )
        bull = self.mk(
            "livestock",
            Animal,
            tag="BV-001",
            species=cattle,
            breed="Goudali",
            sex="M",
            born_on=self.ago(1800),
            origin="bought",
            pen="Pâturage Nord",
        )
        cows = [
            self.mk(
                "livestock",
                Animal,
                tag=f"BV-{i:03d}",
                species=cattle,
                breed="Goudali",
                sex="F",
                born_on=self.ago(900 + 60 * i),
                origin="bought" if i < 6 else "born",
                pen="Pâturage Nord",
            )
            for i in range(2, 14)
        ]
        for i, cow in enumerate(cows):
            for k in range(3):
                self.mk(
                    "livestock",
                    Weighing,
                    animal=cow,
                    date=self.ago(90 - 30 * k),
                    weight_kg=Decimal(300 + 12 * i + 15 * k),
                )
            if i < 5:
                b = self.mk("livestock", Breeding, female=cow, male=bull, served_on=self.ago(80 + 20 * i))
                if i < 3:
                    self.act("livestock", b, "confirm")
        if poultry := Species.objects.filter(entity=self.e, managed_as="batch").first():
            for j, (days, cnt) in enumerate(((35, 1000), (12, 1500))):
                bt = self.mk(
                    "livestock",
                    Batch,
                    code=f"PC-{j + 1:02d}",
                    species=poultry,
                    placed_on=self.ago(days),
                    initial_count=cnt,
                    chick_cost=Decimal(cnt * 450),
                    house=f"Bâtiment {j + 1}",
                )
                self.call("livestock", bt, "mortality", count=cnt // 50, cause="Stress thermique")
        self.stdout.write(f"livestock: {len(cows) + 1} bovins, lots de volailles")

    # ── 84 Pêche et aquaculture ───────────────────────────────────────────────────────────
    def fishery(self):
        from modules.fishery.models import Catch, FishSpecies, Licence, Stocking, Trip, Unit, Vessel, WaterReading

        if self.skip("fishery", Unit):
            return
        self.defaults("fishery")
        species = list(FishSpecies.objects.filter(entity=self.e)[:4])
        tilapia = species[0]
        units = [
            self.mk("fishery", Unit, code=f"ET{i}", kind="pond", volume_m3=Decimal(600 + 200 * i)) for i in range(1, 4)
        ]
        for i, u in enumerate(units):
            st = self.mk(
                "fishery",
                Stocking,
                code=f"AL-{i + 1:02d}",
                unit=u,
                species=tilapia,
                stocked_on=self.ago(150 - 40 * i),
                initial_count=3000,
                initial_avg_g=Decimal("5"),
                fingerling_cost=Decimal("150000"),
            )
            for k in range(3):
                self.call(
                    "fishery",
                    st,
                    "sample",
                    date=self.ago(90 - 40 * i - 20 * k).isoformat(),
                    fish_weighed=30,
                    total_g=str(30 * (40 + 60 * k + 30 * (2 - i))),
                    dead=15,
                )
            self.mk(
                "fishery",
                WaterReading,
                unit=u,
                at=timezone.now() - dt.timedelta(hours=6 + i),
                oxygen_mg_l=Decimal(["6.2", "5.1", "3.4"][i]),
                temperature_c=Decimal("27.5"),
                ph=Decimal("7.2"),
            )
        owner = _contact(self.e, "Coopérative des pêcheurs de Kribi", kind="company")
        boat = self.mk(
            "fishery", Vessel, name="Ndolo I", registration="KRB-0142", length_m=Decimal("11.5"), owner=owner
        )
        self.mk(
            "fishery",
            Licence,
            vessel=boat,
            number=f"LIC-{self.today.year}-142",
            valid_from=self.ago(200),
            valid_to=self.today + dt.timedelta(days=165),
            gear="Filet maillant",
            zone="Côte sud",
            fee=Decimal("75000"),
        )
        for d in range(4):
            t = self.mk(
                "fishery",
                Trip,
                vessel=boat,
                departed_at=timezone.now() - dt.timedelta(days=3 + 7 * d),
                zone="Côte sud",
                gear="Filet maillant",
                crew=4,
                fuel_cost=Decimal("45000"),
            )
            for sp in species[1:3] or species:
                self.mk("fishery", Catch, trip=t, species=sp, weight_kg=Decimal(self.rnd.randint(80, 260)))
            self.act("fishery", t, "land")
        self.stdout.write(f"fishery: {len(units)} étangs empoissonnés, 4 marées débarquées")

    # ── 85 Mines et carrières ─────────────────────────────────────────────────────────────
    def mining(self):
        from modules.mining.models import EnvReading, Material, Production, Site, Title

        if self.skip("mining", Title):
            return
        self.defaults("mining")
        holder = _contact(self.e, "Carrières du Centre SA", kind="company")
        title = self.mk(
            "mining",
            Title,
            number="AE-CAR-2024-017",
            kind="quarry",
            holder=holder,
            area_ha=Decimal("12.5"),
            valid_from=self.ago(700),
            valid_to=self.today + dt.timedelta(days=1100),
            annual_cap_t=Decimal("120000"),
        )
        sites = [
            self.mk("mining", Site, code=c, name=n, title=title)
            for c, n in (("NKO", "Carrière de Nkometou"), ("OLE", "Front d'Olembé"))
        ]
        mats = list(Material.objects.filter(entity=self.e)[:3])
        for d in range(1, 41):
            day = self.ago(d)
            if day.weekday() == 6:
                continue
            for s in sites:
                self.mk(
                    "mining",
                    Production,
                    site=s,
                    date=day,
                    material=mats[d % len(mats)],
                    quantity=Decimal(self.rnd.randint(180, 420)),
                    shift="jour",
                )
        for i, s in enumerate(sites):
            for k, (par, val) in enumerate((("dust", 45 + 40 * i), ("noise", 68 + 9 * i))):
                self.mk(
                    "mining",
                    EnvReading,
                    site=s,
                    at=timezone.now() - dt.timedelta(days=k + 1),
                    parameter=par,
                    value=Decimal(val),
                )
        self.stdout.write(f"mining: 1 titre, {len(sites)} sites, 40 jours de production")
