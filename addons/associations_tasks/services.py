from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


def validate_link(link) -> None:
    if link.section_id and link.section.association_id != link.association_id:
        raise ValidationError({"section": [_("Cette section ne dépend pas de cette association.")]})
    if link.task.entity_id != link.entity_id:
        raise ValidationError({"task": [_("La tâche appartient à une autre entité.")]})
