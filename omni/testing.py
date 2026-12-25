"""Test factories shared by core and module tests (factory_boy)."""
from __future__ import annotations

import factory
from django.contrib.auth import get_user_model

from omni.core.models import Assignment, Entity, Grant, Organisation, Position, Unit


class OrganisationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Organisation

    name = factory.Sequence(lambda n: f"Organisation {n}")


class EntityFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Entity

    organisation = factory.SubFactory(OrganisationFactory)
    name = factory.Sequence(lambda n: f"Entity {n}")
    country = "CM"
    currency = "XAF"


class UnitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Unit

    entity = factory.SubFactory(EntityFactory)
    name = factory.Sequence(lambda n: f"Unit {n}")


class PositionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Position

    unit = factory.SubFactory(UnitFactory)
    title = factory.Sequence(lambda n: f"Position {n}")


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"user{n}")
    password = factory.PostGenerationMethodCall("set_password", "pass")


def holder(position: Position, *perms: str, scope: str = Grant.Scope.ENTITY, deny: bool = False, user=None,
           **assignment) -> object:
    """Create (or reuse) a user assigned to `position`, and grant `perms` to the position."""
    user = user or UserFactory()
    Assignment.objects.create(user=user, position=position, **assignment)
    for p in perms:
        Grant.objects.create(position=position, permission=p, scope=scope, deny=deny)
    return user


def contact(entity: Entity, name: str = "Ministère", kind: str = "company"):
    from modules.contacts.models import Contact  # test helper only: the common third-party object
    return Contact.objects.create(entity=entity, name=name, kind=kind)
