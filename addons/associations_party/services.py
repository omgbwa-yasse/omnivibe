from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


def validate_representation(rep) -> None:
    if not rep.association.type.is_party:
        raise ValidationError({"association": [_("Cette association n'est pas configurée comme parti politique.") ]})
    if rep.parent_id:
        if rep.parent.association_id != rep.association_id:
            raise ValidationError({"parent": [_("La représentation parent appartient à un autre parti.") ]})
        node, seen = rep.parent, {rep.pk}
        while node is not None:
            if node.pk in seen:
                raise ValidationError({"parent": [_("Une représentation ne peut pas être son propre parent.") ]})
            seen.add(node.pk)
            node = node.parent


def validate_mandate(mandate) -> None:
    if mandate.member.association_id != mandate.representation.association_id:
        raise ValidationError({"member": [_("Ce militant n'appartient pas à ce parti.") ]})
