"""Idempotent reference data of module 63 (T11): categories, options and insurances, duration bands,
damage catalogue. Never overwrites a customisation."""

from decimal import Decimal as D

from omni.vertical import seed

from .models import Category, DamageType, DurationBand, Extra


def install(entity) -> int:
    n = seed(Category, entity, [
        {"code": "eco", "name": "Économique", "acriss": "ECMN", "daily_rate": D("25000"), "extra_km_rate": D("150"),
         "deposit": D("150000"), "excess": D("300000")},
        {"code": "suv", "name": "SUV / 4x4", "acriss": "IFMN", "daily_rate": D("60000"), "extra_km_rate": D("250"),
         "deposit": D("400000"), "excess": D("800000"), "min_driver_age": 25, "min_licence_years": 3},
        {"code": "van", "name": "Utilitaire", "acriss": "FVMN", "seats": 3, "daily_rate": D("45000"),
         "extra_km_rate": D("200"), "deposit": D("300000"), "excess": D("600000")},
    ])
    n += seed(Extra, entity, [
        {"code": "cdw", "name": "Rachat partiel de franchise", "kind": "insurance", "price": D("7500"),
         "excess_after": D("100000")},
        {"code": "scdw", "name": "Rachat total de franchise", "kind": "insurance", "price": D("15000"),
         "excess_after": D("0")},
        {"code": "child_seat", "name": "Siège enfant", "price": D("3000"), "max_days": 10, "quantity": 4},
        {"code": "gps", "name": "GPS", "price": D("4000"), "max_days": 10, "quantity": 3},
        {"code": "driver", "name": "Chauffeur", "kind": "service", "price": D("15000")},
        {"code": "delivery", "name": "Livraison du véhicule", "kind": "service", "pricing": "per_rental",
         "price": D("10000")},
    ])
    n += seed(DurationBand, entity, [
        {"code": "week", "name": "7 jours et plus", "min_days": 7, "discount": D("10")},
        {"code": "month", "name": "28 jours et plus", "min_days": 28, "discount": D("25")},
    ])
    n += seed(DamageType, entity, [
        {"code": "mirror", "name": "Rétroviseur", "zone": "rétroviseur", "cost": D("35000")},
        {"code": "bumper", "name": "Rayure de pare-chocs", "zone": "pare-chocs", "cost": D("60000")},
        {"code": "windscreen", "name": "Impact de pare-brise", "zone": "pare-brise", "cost": D("45000")},
        {"code": "tyre", "name": "Pneu", "zone": "pneu", "cost": D("55000")},
        {"code": "rim", "name": "Jante rayée", "zone": "jante", "cost": D("25000")},
        {"code": "interior", "name": "Salissure intérieure", "zone": "habitacle", "cost": D("15000")},
    ])
    return n
