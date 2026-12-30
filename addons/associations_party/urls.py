from omni.vertical import VResource, side_menu

from .models import PartyMandate, PartyRepresentation, RepresentationLevel
from .services import validate_mandate, validate_representation

M = "associations_party"
R = [
    VResource(
        model=RepresentationLevel,
        endpoint=f"{M}/levels",
        module=M,
        label="Niveaux de représentation",
        group="Partis politiques",
        fields=["id", "entity_id", "code", "name", "order", "is_active"],
        writable=["code", "name", "order", "is_active"],
        filters=set(),
        ordering="order",
    ),
    VResource(
        model=PartyRepresentation,
        endpoint=f"{M}/representations",
        module=M,
        label="Représentations du parti",
        group="Partis politiques",
        fields=["id", "entity_id", "association_id", "parent_id", "level_id", "code", "name", "country", "city", "constituency", "address"],
        writable=["association_id", "parent_id", "level_id", "code", "name", "country", "city", "constituency", "address"],
        validate=validate_representation,
        filters={"association_id", "parent_id", "level_id", "status"},
        ordering="name",
    ),
    VResource(
        model=PartyMandate,
        endpoint=f"{M}/mandates",
        module=M,
        label="Mandats des représentants",
        group="Partis politiques",
        fields=["id", "entity_id", "representation_id", "member_id", "role", "start", "end"],
        writable=["representation_id", "member_id", "role", "start", "end"],
        validate=validate_mandate,
        filters={"representation_id", "member_id"},
        association_filter="representation__association_id",
        ordering="-start",
    ),
]
side_menu(M, "representations", "mandates")
urlpatterns = [u for r in R for u in r.urls()]
