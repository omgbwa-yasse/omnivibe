from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


def validate_account(account) -> None:
    if account.member_id and account.member.entity_id != account.entity_id:
        raise ValidationError({"member_id": [_("Choose a member from this entity.")]})
    if account.user_id:
        if not account.user.is_active:
            raise ValidationError({"user_id": [_("Choose an active user account.")]})
        if not account.user.email:
            raise ValidationError({"user_id": [_("The selected user account has no email address.")]})
        account.email = account.user.email
        account.status = account.Status.ACTIVE
    else:
        account.status = account.Status.INVITED


def invite(account, actor=None) -> None:
    account.status = "invited"
    account.save(update_fields=["status", "updated_at"])
