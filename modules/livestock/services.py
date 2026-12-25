"""Rules of module 83 (RG01–RG09)."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core.permissions import ensure_perm
from omni.core.settings import get_setting
from omni.vertical import bill, require, stock_move

from .models import Animal, Batch, Breeding, Feeding, Mortality, Sale, Treatment

M = "livestock"
ZERO = Decimal("0")


def _p(key, e):
    return get_setting(M, key, entity=e)


def validate_animal(a: Animal) -> None:
    """RG01 parents: mother female and father male of the same species, both born before."""
    require(a.species.managed_as == "animal", "RG01", _("This species is managed in batches."), "species")
    for parent, sex in ((a.mother, "F"), (a.father, "M")):
        if parent:
            require(parent.sex == sex and parent.species_id == a.species_id, "RG01", _("Inconsistent parent."))
            require(not (a.born_on and parent.born_on) or parent.born_on < a.born_on, "RG01",
                    _("A parent must be older."))


def validate_batch(b: Batch) -> None:
    if not b.pk:
        b.count = b.initial_count


def withdrawal_until(*, animal: Animal | None = None, batch: Batch | None = None, product: str = "meat") -> dt.date | None:
    """End of the longest running withdrawal period for meat, milk or eggs."""
    qs = Treatment.objects.filter(animal=animal) if animal else Treatment.objects.filter(batch=batch)
    ends = [t.date + dt.timedelta(days=getattr(t, f"{product}_withdrawal_days")) for t in qs]
    return max(ends) if ends else None


def validate_treatment(t: Treatment) -> None:
    """RG02 a treatment concerns either an animal or a batch; withdrawal periods at least P01 days for an
    antibiotic cure when the product gives none (precaution)."""
    require(bool(t.animal_id) != bool(t.batch_id), "RG02", _("Choose an animal or a batch."))
    if t.kind == "cure" and not t.meat_withdrawal_days:
        t.meat_withdrawal_days = int(_p("withdrawal.default_meat_days", t.entity_id))


def validate_breeding(b: Breeding) -> None:
    """RG03 the female is present and adult (≥ P02 months), not already pregnant; expected date by species."""
    f = b.female
    require(f.sex == "F" and f.status == "alive", "RG03", _("Choose a present female."), "female")
    if f.born_on:
        require((b.served_on - f.born_on).days >= int(_p("breeding.min_age_months", b.entity_id)) * 30, "RG03",
                _("Female too young."), "female")
    if not b.pk:
        require(not Breeding.objects.filter(female=f, status__in=["served", "pregnant"]).exists(), "RG03",
                _("A breeding is already in progress."))
    b.expected_on = b.served_on + dt.timedelta(days=f.species.gestation_days)


@transaction.atomic
def record_birth(b: Breeding, actor, data) -> list[Animal]:
    """F04 birth: creates the young with their parents; tags follow the given list."""
    ensure_perm(actor, f"{M}.add_animal", entity_id=b.entity_id)
    require(b.status in ("served", "pregnant"), "RG04", _("No breeding in progress."))
    date = dt.date.fromisoformat(data["date"])
    young = []
    for tag, sex in data["young"]:
        a = Animal(entity_id=b.entity_id, tag=tag, species=b.female.species, breed=b.female.breed, sex=sex,
                   born_on=date, mother=b.female, father=b.male, created_by=actor)
        validate_animal(a)
        a.save()
        young.append(a)
    Breeding.objects.filter(pk=b.pk).update(status="born", born_count=len(young))
    return young


@transaction.atomic
def feed(batch: Batch | None, actor, data) -> Feeding:
    """F05 feed distributed is taken from stock (P03)."""
    from modules.products.models import Product
    entity_id = batch.entity_id if batch else int(data["entity_id"])
    ensure_perm(actor, f"{M}.add_feeding", entity_id=entity_id)
    prod = Product.objects.get(pk=data["product_id"], entity_id=entity_id)
    qty = Decimal(str(data["quantity_kg"]))
    if _p("stock.consume_feed", entity_id):
        stock_move(entity_id=entity_id, product=prod, quantity=qty, kind="consumption",
                   reference=f"{M}.feed:{batch.code if batch else data.get('pen', '')}", actor=actor)
    return Feeding.objects.create(entity_id=entity_id, batch=batch, pen=data.get("pen", ""),
                                  date=data.get("date") or timezone.localdate(), product=prod, quantity_kg=qty,
                                  cost=qty * Decimal(str(data.get("unit_cost", getattr(prod, "cost", 0) or 0))),
                                  created_by=actor)


@transaction.atomic
def record_mortality(batch: Batch, actor, data) -> Mortality:
    """RG05 mortality cannot exceed the birds present; above P04 % in a day raises an alert event."""
    ensure_perm(actor, f"{M}.change_batch", entity_id=batch.entity_id)
    b = Batch.objects.select_for_update().get(pk=batch.pk)
    n = int(data["count"])
    require(0 < n <= b.count, "RG05", _("Only %(c)s present.") % {"c": b.count}, "count")
    m = Mortality.objects.create(entity_id=b.entity_id, batch=b, date=data.get("date") or timezone.localdate(),
                                 count=n, cause=data.get("cause", ""), created_by=actor)
    b.count -= n
    b.save(update_fields=["count"])
    if n * 100 >= b.initial_count * Decimal(str(_p("mortality.alert_rate", b.entity_id))):
        from omni.vertical import emit, payload
        emit("livestock.batch.mortality_alert", payload(b, actor, count=n))
    return m


@transaction.atomic
def sell(*, entity_id: int, actor, data) -> Sale:
    """F06 sale or slaughter. RG06 not during a meat withdrawal period (sanitary rule);
    RG07 a batch sells at most the birds present; invoiced through module 17."""
    ensure_perm(actor, f"{M}.add_sale", entity_id=entity_id)
    date = dt.date.fromisoformat(data["date"]) if data.get("date") else timezone.localdate()
    animal = Animal.objects.get(pk=data["animal_id"], entity_id=entity_id) if data.get("animal_id") else None
    batch = Batch.objects.select_for_update().get(pk=data["batch_id"], entity_id=entity_id) if data.get("batch_id") else None
    require(bool(animal) != bool(batch), "RG07", _("Choose an animal or a batch."))
    count = 1 if animal else int(data["count"])
    if animal:
        require(animal.status == "alive", "RG07", _("Animal not present."))
    else:
        require(0 < count <= batch.count, "RG07", _("Only %(c)s present.") % {"c": batch.count}, "count")
    until = withdrawal_until(animal=animal, batch=batch)
    require(not until or date > until, "RG06", _("Withdrawal period running until %(d)s.") % {"d": until})
    from modules.contacts.models import Contact
    buyer = Contact.objects.get(pk=data["buyer_id"])
    amount = Decimal(str(data["amount"]))
    inv = bill(entity_id=entity_id, customer=buyer, actor=actor, origin=f"{M}:sale", lines=[
        {"label": str(animal) if animal else _("%(n)s × lot %(b)s") % {"n": count, "b": batch.code},
         "quantity": 1, "unit_price": amount, "tax_rate": 0}])
    s = Sale.objects.create(entity_id=entity_id, buyer=buyer, date=date, animal=animal, batch=batch, count=count,
                            weight_kg=Decimal(str(data.get("weight_kg", 0))), amount=amount,
                            slaughter=data.get("slaughter", True), invoice_number=inv.number, created_by=actor)
    if animal:
        Animal.objects.filter(pk=animal.pk).update(status="slaughtered" if s.slaughter else "sold")
    else:
        batch.count -= count
        batch.status = "closed" if batch.count == 0 else batch.status
        batch.save(update_fields=["count", "status"])
    return s


def batch_performance(b: Batch, actor=None, data=None) -> dict:
    """R01 batch: mortality %, average weight, FCR (feed kg / live weight kg produced), cost per bird."""
    dead = b.mortalities.aggregate(s=Sum("count"))["s"] or 0
    feed = b.feedings.aggregate(q=Sum("quantity_kg"), c=Sum("cost"))
    w = b.weighings.order_by("-date").first()
    sold = b.sales.aggregate(n=Sum("count"), kg=Sum("weight_kg"), a=Sum("amount"))
    live_kg = (sold["kg"] or ZERO) + (w.weight_kg * b.count if w else ZERO)
    cost = b.chick_cost + (feed["c"] or ZERO)
    return {"mortality_pct": round(dead * 100 / b.initial_count, 2) if b.initial_count else 0,
            "present": b.count, "avg_weight": w.weight_kg if w else None,
            "fcr": ((feed["q"] or ZERO) / live_kg).quantize(Decimal("0.01")) if live_kg else None,
            "cost": cost, "revenue": sold["a"] or ZERO, "margin": (sold["a"] or ZERO) - cost}


def daily_gain(a: Animal, actor=None, data=None) -> dict:
    """R02 average daily gain between the first and last weighing (g/day)."""
    ws = list(a.weighings.order_by("date"))
    if len(ws) < 2 or ws[-1].date == ws[0].date:
        return {"adg_g": None}
    return {"adg_g": int((ws[-1].weight_kg - ws[0].weight_kg) * 1000 / (ws[-1].date - ws[0].date).days),
            "last_kg": ws[-1].weight_kg}


def calvings_due(*, entity_id: int, days: int = 30) -> list[dict]:
    """R03 expected births in the coming days."""
    limit = timezone.localdate() + dt.timedelta(days=days)
    return [{"female": b.female.tag, "expected": b.expected_on}
            for b in Breeding.objects.filter(entity_id=entity_id, status__in=["served", "pregnant"],
                                             expected_on__lte=limit).select_related("female")]
