from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from omni.core import audit
from omni.core.permissions import PermissionDenied

from .models import Delegation, MemberRight, PortalAccount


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


# ── Management rights inside one association ─────────────────────────────────────────────────
def validate_right(right) -> None:
    if right.member_id and right.archived_at is None and right.member.status != "active":
        raise ValidationError({"member_id": [_("Choose an active member.")]})


def _current(model, **filters):
    """Rows neither archived nor expired."""
    return model.objects.filter(archived_at__isnull=True, **filters).filter(
        Q(valid_until__isnull=True) | Q(valid_until__gte=timezone.localdate()))


def _has_access(member_id: int) -> bool:
    return PortalAccount.objects.filter(
        member_id=member_id, member__status="active", user__is_active=True, status=PortalAccount.Status.ACTIVE,
        archived_at__isnull=True).exists()


def own_areas(member_id: int) -> tuple[set[str], set[str]]:
    """Areas a member holds through profiles, and those among them that he may delegate."""
    held: set[str] = set()
    delegable: set[str] = set()
    for right in _current(MemberRight, member_id=member_id).select_related("profile"):
        profile = right.profile
        if profile.is_active and profile.archived_at is None:
            held |= profile.areas
            if profile.can_delegate:
                delegable |= profile.areas
    return held, delegable


def is_effective(delegation) -> bool:
    """A delegation never outlives the right of the person who gave it."""
    return _has_access(delegation.grantor_id) and delegation.area in own_areas(delegation.grantor_id)[1]


def areas_of(member) -> set[str]:
    """Areas the member manages today: his profiles, plus what other managers lend him."""
    if member.status != "active":
        return set()
    lent = {d.area for d in _current(Delegation, member_id=member.pk) if is_effective(d)}
    return own_areas(member.pk)[0] | lent


def delegate(*, account, member, area: str, valid_until=None) -> Delegation:
    """A manager lends an area he holds by profile. What was lent to him cannot be lent again."""
    grantor = account.member
    if grantor.status != "active" or area not in own_areas(grantor.pk)[1]:
        raise PermissionDenied("associations_portal.delegate")
    if member.pk == grantor.pk:
        raise ValidationError({"member_id": [_("Choose another member.")]})
    if member.association_id != grantor.association_id or not _has_access(member.pk):
        raise ValidationError({"member_id": [_("Choose an active member who has a portal account.")]})
    if valid_until and valid_until < timezone.localdate():
        raise ValidationError({"valid_until": [_("The date is in the past.")]})
    with transaction.atomic():
        row = Delegation.objects.select_for_update().filter(
            grantor=grantor, member=member, area=area, archived_at__isnull=True).first()
        if row is None:
            row = Delegation(entity_id=grantor.entity_id, grantor=grantor, member=member, area=area,
                             created_by=account.user)
        row.valid_until, row.updated_by = valid_until, account.user
        row.save()
        audit.log(actor=account.user, action="delegate", obj=row,
                  data={"member": member.pk, "area": area, "until": str(valid_until or "")})
    return row


def revoke(*, account, delegation) -> None:
    """The person who delegated, or any manager who may delegate this area in the same association."""
    member = account.member
    if delegation.grantor_id != member.pk and delegation.area not in own_areas(member.pk)[1]:
        raise PermissionDenied("associations_portal.delegate")
    delegation.archived_at, delegation.updated_by = timezone.now(), account.user
    delegation.save(update_fields=["archived_at", "updated_by", "updated_at"])
    audit.log(actor=account.user, action="revoke", obj=delegation, data={"area": delegation.area})


# ── Promises of dues ─────────────────────────────────────────────────────────────────────────
def guard_accept_pledge(pledge, actor, data) -> None:
    """The accepted promise becomes a due of this member alone, paid and followed like any other."""
    from modules.associations.models import DuesCall, DuesLine

    member = pledge.member
    if member.status != "active":
        raise ValidationError(_("Only an active member can do this."))
    today = timezone.localdate()
    due_date = max(pledge.due_date, today)                        # never late on the day it is accepted
    call = DuesCall.objects.create(
        entity_id=pledge.entity_id, association_id=member.association_id, section_id=member.section_id,
        period=pledge.period, label=pledge.label, period_start=today, due_date=due_date, expected=pledge.amount,
        status=DuesCall.Status.ISSUED, created_by=actor, updated_by=actor)
    pledge.line = DuesLine.objects.create(
        entity_id=pledge.entity_id, call=call, member=member, amount=pledge.amount, due_date=due_date,
        created_by=actor, updated_by=actor)
