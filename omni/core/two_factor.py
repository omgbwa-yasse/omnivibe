"""Two-factor authentication (module 2): TOTP + single-use recovery codes.

- setup → secret (shown once, to type or scan into an authenticator app), not active yet;
- confirm with a first code → active, 10 recovery codes shown once (only their hashes are kept);
- login: password, then a code (or a recovery code) within 5 minutes;
- 5 wrong codes → 5-minute lock; a TOTP code can never be used twice.
"""
from __future__ import annotations

import hashlib
import secrets

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from . import audit, totp
from .models import TwoFactor
from .secrets import decrypt_json, encrypt_json

MAX_FAILURES, LOCK_SECONDS, RECOVERY_CODES = 5, 300, 10


def _hash(code: str) -> str:
    return hashlib.sha256(code.replace("-", "").strip().lower().encode()).hexdigest()


def _secret(tf: TwoFactor) -> str:
    return decrypt_json(tf.secret_encrypted)["secret"]


def get(user) -> TwoFactor | None:
    return TwoFactor.objects.filter(user=user).first()


def is_enabled(user) -> bool:
    tf = get(user)
    return bool(tf and tf.enabled)


def _locked(user) -> bool:
    return int(cache.get(f"omni-2fa-fail:{user.pk}", 0)) >= MAX_FAILURES


def _fail(user) -> None:
    key = f"omni-2fa-fail:{user.pk}"
    cache.set(key, int(cache.get(key, 0)) + 1, LOCK_SECONDS)


@transaction.atomic
def setup(*, user) -> dict:
    """A01 — new secret, inactive until confirmed. Refused while 2FA is active."""
    tf = get(user)
    if tf and tf.enabled:
        raise ValidationError({"__all__": [_("Two-factor authentication is already active.")]})
    secret = totp.new_secret()
    TwoFactor.objects.update_or_create(user=user, defaults={
        "secret_encrypted": encrypt_json({"secret": secret}), "confirmed_at": None, "last_counter": -1,
        "recovery_hashes": []})
    return {"secret": secret, "uri": totp.otpauth_uri(secret, account=user.get_username())}


def _new_recovery(tf: TwoFactor) -> list[str]:
    codes = [f"{secrets.token_hex(2)}-{secrets.token_hex(2)}" for _ in range(RECOVERY_CODES)]
    tf.recovery_hashes = [_hash(c) for c in codes]
    return codes


@transaction.atomic
def confirm(*, user, code: str) -> list[str]:
    """A02 — first code: 2FA becomes active; returns the recovery codes (shown once)."""
    tf = get(user)
    if tf is None or tf.enabled:
        raise ValidationError({"__all__": [_("Start the setup first.")]})
    counter = totp.verify(_secret(tf), code, last_counter=tf.last_counter)
    if counter is None:
        raise ValidationError({"code": [_("Invalid code. Check the time of your phone.")]})
    tf.confirmed_at, tf.last_counter = timezone.now(), counter
    codes = _new_recovery(tf)
    tf.save()
    audit.log(actor=user, action="auth.2fa_enabled", obj=tf)
    return codes


@transaction.atomic
def check(*, user, code: str) -> bool:
    """A03 — a TOTP code (once) or an unused recovery code (consumed). Counts failures."""
    if _locked(user):
        raise ValidationError({"code": [_("Too many wrong codes. Try again in 5 minutes.")]})
    tf = TwoFactor.objects.select_for_update().filter(user=user, confirmed_at__isnull=False).first()
    if tf is None:
        return True
    counter = totp.verify(_secret(tf), code, last_counter=tf.last_counter)
    if counter is not None:
        tf.last_counter = counter
        tf.save(update_fields=["last_counter"])
        cache.delete(f"omni-2fa-fail:{user.pk}")
        return True
    h = _hash(code)
    if h in tf.recovery_hashes:
        tf.recovery_hashes = [x for x in tf.recovery_hashes if x != h]
        tf.save(update_fields=["recovery_hashes"])
        audit.log(actor=user, action="auth.2fa_recovery_used", obj=tf, data={"left": len(tf.recovery_hashes)})
        cache.delete(f"omni-2fa-fail:{user.pk}")
        return True
    _fail(user)
    return False


@transaction.atomic
def disable(*, user, password: str, code: str) -> None:
    """A04 — needs the password and a valid code."""
    if not user.check_password(password):
        raise ValidationError({"password": [_("Wrong password.")]})
    if not check(user=user, code=code):
        raise ValidationError({"code": [_("Invalid code.")]})
    tf = get(user)
    if tf:
        audit.log(actor=user, action="auth.2fa_disabled", obj=tf)
        tf.delete()


@transaction.atomic
def regenerate_recovery(*, user, code: str) -> list[str]:
    """A05 — new recovery codes (the old ones stop working)."""
    if not check(user=user, code=code):
        raise ValidationError({"code": [_("Invalid code.")]})
    tf = get(user)
    if tf is None or not tf.enabled:
        raise ValidationError({"__all__": [_("Two-factor authentication is not active.")]})
    codes = _new_recovery(tf)
    tf.save(update_fields=["recovery_hashes"])
    audit.log(actor=user, action="auth.2fa_recovery_regenerated", obj=tf)
    return codes


def status(user) -> dict:
    tf = get(user)
    return {"enabled": bool(tf and tf.enabled), "recovery_left": len(tf.recovery_hashes) if tf and tf.enabled else 0,
            "confirmed_at": tf.confirmed_at if tf else None}


# ---- organisation policy (who must use a second factor) ------------------------------------------

def _is_admin(user) -> bool:
    """Installation administrators and anyone holding a module administration right today."""
    if user.is_superuser:
        return True
    from django.db.models import Q

    from .models import Assignment, Grant
    today = timezone.localdate()
    positions = Assignment.objects.filter(user_id=user.pk, starts_on__lte=today).filter(
        Q(ends_on__isnull=True) | Q(ends_on__gte=today)).values("position_id")
    return Grant.objects.filter(Q(position_id__in=positions) | Q(user_id=user.pk), deny=False).filter(
        Q(permission__endswith=".admin") | Q(permission__startswith="api.manage")).exists()


POLICY_CACHE = "omni-2fa-policy-any"


def _any_policy() -> bool:
    """Cheap short-cut for every request: does any organisation require 2FA at all?"""
    from .models import Organisation
    value = cache.get(POLICY_CACHE)
    if value is None:
        value = Organisation.objects.exclude(two_factor_policy=Organisation.TwoFactorPolicy.OPTIONAL).exists()
        cache.set(POLICY_CACHE, value, 60)
    return bool(value)


def required_for(user) -> bool:
    """True when an organisation of the user requires 2FA for them."""
    if not getattr(user, "is_authenticated", False) or not _any_policy():
        return False
    from .models import Organisation
    from .permissions import accessible_entities
    policies = set(Organisation.objects.filter(entities__in=accessible_entities(user))
                   .values_list("two_factor_policy", flat=True))
    if user.is_superuser and not policies:
        policies = set(Organisation.objects.values_list("two_factor_policy", flat=True))
    if Organisation.TwoFactorPolicy.EVERYONE in policies:
        return True
    return Organisation.TwoFactorPolicy.ADMINS in policies and _is_admin(user)


def setup_required(user) -> bool:
    return required_for(user) and not is_enabled(user)


# Paths a user who must set up 2FA can still reach (everything else answers 403 two_factor_setup_required).
ALLOWED_DURING_SETUP = ("/api/v1/auth/",)


class SetupRequiredPermission:
    """DRF permission added to every view: blocks the API until the required 2FA is set up."""

    message = _("Two-factor authentication is required by your organisation: set it up first.")
    code = "two_factor_setup_required"

    def has_permission(self, request, view) -> bool:
        if request.path.startswith(ALLOWED_DURING_SETUP):
            return True
        return not setup_required(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        return True


def set_policy(*, actor, organisation, policy: str):
    """Installation administrators only; journaled."""
    from .models import Organisation
    from .permissions import PermissionDenied
    if not actor.is_superuser:
        raise PermissionDenied("omni.security_policy")
    if policy not in Organisation.TwoFactorPolicy.values:
        raise ValidationError({"two_factor_policy": [_("Unknown policy.")]})
    before = organisation.two_factor_policy
    organisation.two_factor_policy = policy
    organisation.save(update_fields=["two_factor_policy"])
    cache.delete(POLICY_CACHE)
    audit.log(actor=actor, action="security.two_factor_policy", obj=organisation, data={"before": before,
                                                                                        "after": policy})
    return organisation
