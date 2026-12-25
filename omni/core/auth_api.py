"""Authentication endpoints: login (token), logout, current user."""
from __future__ import annotations

from django.contrib.auth import authenticate, get_user_model
from django.core import signing
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from . import two_factor
from .permissions import accessible_entities
from .signals import login_attempt

CHALLENGE_SALT, CHALLENGE_AGE = "omni.2fa.login", 300


def _me(user) -> dict:
    return {
        "id": user.id,
        "username": user.get_username(),
        "name": user.get_full_name() or user.get_username(),
        "is_superuser": user.is_superuser,
        "entity_ids": list(accessible_entities(user).values_list("id", flat=True)),
        "two_factor": two_factor.is_enabled(user),
        "two_factor_setup_required": two_factor.setup_required(user),
    }


def _invalid(field: str, msg: str, status_code: int = 422) -> Response:
    return Response({"message": msg, "errors": {field: [msg]}}, status=status_code)


@extend_schema(
    request=inline_serializer("Login", {"username": serializers.CharField(), "password": serializers.CharField()}),
    responses={200: inline_serializer("LoginResult", {"token": serializers.CharField()})},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    user = authenticate(request, username=request.data.get("username", ""),
                        password=request.data.get("password", ""))
    username = str(request.data.get("username", ""))
    if user is None or not user.is_active:
        login_attempt.send(sender=None, request=request, username=username, user=None, outcome="failure")
        return _invalid("__all__", _("Invalid username or password."))
    if two_factor.is_enabled(user):
        login_attempt.send(sender=None, request=request, username=username, user=user, outcome="2fa_required")
        # No token yet: the second step must prove the code within CHALLENGE_AGE seconds.
        return Response({"two_factor_required": True,
                         "challenge": signing.dumps({"u": user.pk}, salt=CHALLENGE_SALT)})
    login_attempt.send(sender=None, request=request, username=username, user=user, outcome="success")
    token, _created = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": _me(user)})


@extend_schema(request=inline_serializer("Login2FA", {"challenge": serializers.CharField(),
                                                      "code": serializers.CharField()}))
@api_view(["POST"])
@permission_classes([AllowAny])
def login_two_factor(request):
    """Second step of the login: the challenge of step 1 and a TOTP or recovery code."""
    try:
        data = signing.loads(str(request.data.get("challenge", "")), salt=CHALLENGE_SALT, max_age=CHALLENGE_AGE)
    except signing.BadSignature:
        return _invalid("__all__", _("The sign-in has expired. Enter your password again."))
    user = get_user_model().objects.filter(pk=data.get("u"), is_active=True).first()
    if user is None:
        return _invalid("__all__", _("The sign-in has expired. Enter your password again."))
    try:
        ok = two_factor.check(user=user, code=str(request.data.get("code", "")))
    except ValidationError as e:
        return _invalid("code", e.message_dict["code"][0], 429)
    if not ok:
        login_attempt.send(sender=None, request=request, username=user.get_username(), user=user,
                           outcome="2fa_failure")
        return _invalid("code", _("Invalid code."))
    login_attempt.send(sender=None, request=request, username=user.get_username(), user=user, outcome="success")
    token, _created = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": _me(user)})


def _errors(e: ValidationError) -> Response:
    return Response({"message": _("Correct the fields below."), "errors": e.message_dict}, status=422)


@api_view(["GET"])
def two_factor_status(request):
    return Response(two_factor.status(request.user))


@api_view(["POST"])
def two_factor_setup(request):
    try:
        return Response(two_factor.setup(user=request.user))
    except ValidationError as e:
        return _errors(e)


@api_view(["POST"])
def two_factor_confirm(request):
    try:
        return Response({"recovery_codes": two_factor.confirm(user=request.user,
                                                              code=str(request.data.get("code", "")))})
    except ValidationError as e:
        return _errors(e)


@api_view(["POST"])
def two_factor_disable(request):
    try:
        two_factor.disable(user=request.user, password=str(request.data.get("password", "")),
                           code=str(request.data.get("code", "")))
    except ValidationError as e:
        return _errors(e)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
def two_factor_recovery(request):
    try:
        return Response({"recovery_codes": two_factor.regenerate_recovery(
            user=request.user, code=str(request.data.get("code", "")))})
    except ValidationError as e:
        return _errors(e)


@api_view(["POST"])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(_me(request.user))


@api_view(["GET", "PUT"])
def security_policy(request):
    """Organisation policy for two-factor authentication (installation administrators change it)."""
    from .models import Organisation
    from .permissions import PermissionDenied
    orgs = Organisation.objects.filter(entities__in=accessible_entities(request.user)).distinct()
    if request.method == "PUT":
        org = orgs.filter(pk=request.data.get("organisation")).first()
        if org is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        try:
            two_factor.set_policy(actor=request.user, organisation=org,
                                  policy=str(request.data.get("two_factor_policy", "")))
        except PermissionDenied:
            return Response({"message": _("Only installation administrators can change the policy.")}, status=403)
        except ValidationError as e:
            return _errors(e)
    return Response({"can_edit": request.user.is_superuser,
                     "choices": [{"value": v, "label": str(lbl)} for v, lbl in Organisation.TwoFactorPolicy.choices],
                     "organisations": [{"id": o.pk, "name": o.name, "two_factor_policy": o.two_factor_policy}
                                       for o in orgs]})
