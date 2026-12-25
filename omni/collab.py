"""Collaboration on any record (core): thread, followers, planned activities and attachments.

Every resource (omni.sector and omni.vertical) gets, next to `<endpoint>/<pk>`:

    GET  <endpoint>/<pk>/thread                       messages, followers, activities, attachments
    POST <endpoint>/<pk>/thread       {text, kind}    kind: note (internal) | comment (followers notified)
    POST <endpoint>/<pk>/follow       {follow}        follow or unfollow the record
    POST <endpoint>/<pk>/activities   {kind, summary, due_date, assignee_id, note}
    POST <endpoint>/<pk>/activities/<aid>/done {feedback}   (DELETE cancels)
    POST <endpoint>/<pk>/attachments  multipart `file`
    GET|DELETE <endpoint>/<pk>/attachments/<aid>
    GET  me/activities                                the user's open activities, every application

Rights: whoever can read the record can write in its thread, follow it, plan an activity and attach a file
(as in a shared file); deleting an attachment needs its author. Nothing here changes the record itself.
"""
from __future__ import annotations

import datetime as dt
import json
import mimetypes
from typing import Callable

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import IntegrityError, transaction
from django.http import FileResponse, JsonResponse
from django.urls import path
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt

from omni.core.models import RecordActivity, RecordAttachment, RecordFollower, RecordMessage
from omni.core.permissions import accessible_entities, entity_members

MAX_FILE = 25 * 1024 * 1024
Readable = Callable[[object], object]  # request -> queryset of the records the user may read


def res_model(obj) -> str:
    return obj._meta.label_lower


def _name(user) -> str | None:
    return (user.get_full_name() or user.get_username()) if user else None


def _body(request) -> dict:
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _bad(field: str, message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"message": message, "errors": {field: [message]}}, status=status)


def _notify(obj, *, actor, recipients, title: str, link: str = "") -> None:
    """In-app notification through module 5 when it is installed (silently skipped otherwise)."""
    from django.apps import apps
    if not apps.is_installed("modules.notifications"):
        return
    Notification = apps.get_model("omni_notifications", "Notification")
    rows = [Notification(entity_id=obj.entity_id, recipient_id=uid, kind="record_thread", event="core.thread",
                         title=title[:200], link=link[:200], object_type=res_model(obj), object_id=str(obj.pk),
                         params={"record": str(obj)[:120]})
            for uid in set(recipients) if uid and uid != getattr(actor, "pk", None)]
    Notification.objects.bulk_create(rows)


def follow(obj, user_id: int) -> None:
    try:
        with transaction.atomic():
            RecordFollower.objects.get_or_create(entity_id=obj.entity_id, res_model=res_model(obj), res_id=str(obj.pk),
                                                 user_id=user_id)
    except IntegrityError:
        pass


def followers(obj) -> list[int]:
    return list(RecordFollower.objects.filter(res_model=res_model(obj), res_id=str(obj.pk))
                .values_list("user_id", flat=True))


def post_message(obj, *, actor, text: str, kind: str = "note") -> RecordMessage:
    msg = RecordMessage.objects.create(entity_id=obj.entity_id, res_model=res_model(obj), res_id=str(obj.pk),
                                       author=actor, body=text[:8000], kind=kind)
    follow(obj, actor.pk)
    if kind == RecordMessage.Kind.COMMENT:
        _notify(obj, actor=actor, recipients=followers(obj),
                title=_("%(who)s wrote on %(record)s") % {"who": _name(actor), "record": str(obj)[:80]})
    return msg


def _thread(obj, user) -> dict:
    key = {"res_model": res_model(obj), "res_id": str(obj.pk)}
    users = {u.pk: u for u in get_user_model().objects.filter(
        pk__in=RecordFollower.objects.filter(**key).values("user_id"))}
    return {
        "messages": [{"id": m.id, "kind": m.kind, "body": m.body, "at": m.created_at.isoformat(),
                      "author": _name(m.author), "author_id": m.author_id}
                     for m in RecordMessage.objects.filter(**key).select_related("author")[:200]],
        "followers": [{"id": uid, "name": _name(u)} for uid, u in users.items()],
        "following": user.pk in users,
        "activities": [_activity(a) for a in RecordActivity.objects.filter(**key, done_at__isnull=True)
                       .select_related("assignee")],
        "done": [_activity(a) for a in RecordActivity.objects.filter(**key, done_at__isnull=False)
                 .select_related("assignee", "done_by").order_by("-done_at")[:20]],
        "attachments": [{"id": a.id, "name": a.name, "size": a.size, "mime": a.mime, "at": a.created_at.isoformat(),
                         "by": _name(a.uploaded_by), "by_id": a.uploaded_by_id}
                        for a in RecordAttachment.objects.filter(**key).select_related("uploaded_by")],
    }


def _activity(a: RecordActivity) -> dict:
    today = timezone.localdate()
    return {"id": a.id, "kind": a.kind, "summary": a.summary, "note": a.note, "due_date": a.due_date.isoformat(),
            "assignee": _name(a.assignee), "assignee_id": a.assignee_id,
            "late": a.done_at is None and a.due_date < today, "today": a.done_at is None and a.due_date == today,
            "done_at": a.done_at.isoformat() if a.done_at else None, "feedback": a.feedback,
            "res_model": a.res_model, "res_id": a.res_id}


def urls(endpoint: str, readable: Readable, auth: Callable) -> list:
    """Routes of one resource. `readable(request)` returns the records the user may read (GET rights)."""

    def record(request, pk):
        if denied := auth(request):
            return None, denied
        method = request.method
        request.method = "GET"  # reading rights are enough to collaborate on a record
        try:
            return readable(request).get(pk=pk), None
        except (ObjectDoesNotExist, ValueError, ValidationError):
            return None, JsonResponse({"message": "Not found"}, status=404)
        finally:
            request.method = method

    def thread(request, pk):
        obj, denied = record(request, pk)
        if denied:
            return denied
        if request.method == "POST":
            body = _body(request)
            text = str(body.get("text", "")).strip()
            if not text:
                return _bad("text", _("Write a message first."))
            kind = body.get("kind") if body.get("kind") in RecordMessage.Kind.values else RecordMessage.Kind.NOTE
            post_message(obj, actor=request.user, text=text, kind=kind)
        elif request.method != "GET":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        return JsonResponse(_thread(obj, request.user))

    def follow_view(request, pk):
        obj, denied = record(request, pk)
        if denied:
            return denied
        if request.method != "POST":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        if _body(request).get("follow", True):
            follow(obj, request.user.pk)
        else:
            RecordFollower.objects.filter(res_model=res_model(obj), res_id=str(obj.pk), user=request.user).delete()
        return JsonResponse(_thread(obj, request.user))

    def activities(request, pk):
        obj, denied = record(request, pk)
        if denied:
            return denied
        if request.method != "POST":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        body = _body(request)
        summary = str(body.get("summary", "")).strip()
        if not summary:
            return _bad("summary", _("Say what is to be done."))
        try:
            due = dt.date.fromisoformat(str(body.get("due_date") or timezone.localdate().isoformat()))
        except ValueError:
            return _bad("due_date", _("Invalid date."))
        assignee_id = int(body.get("assignee_id") or request.user.pk)
        if not entity_members(obj.entity_id).filter(pk=assignee_id).exists():
            return _bad("assignee_id", _("Unknown user."))
        kind = body.get("kind") if body.get("kind") in RecordActivity.Kind.values else RecordActivity.Kind.TODO
        RecordActivity.objects.create(entity_id=obj.entity_id, res_model=res_model(obj), res_id=str(obj.pk), kind=kind,
                                      summary=summary[:200], note=str(body.get("note", ""))[:4000], due_date=due,
                                      assignee_id=assignee_id, created_by=request.user)
        follow(obj, assignee_id)
        _notify(obj, actor=request.user, recipients=[assignee_id],
                title=_("Activity for you: %(summary)s") % {"summary": summary[:120]})
        return JsonResponse(_thread(obj, request.user), status=201)

    def activity_done(request, pk, aid):
        obj, denied = record(request, pk)
        if denied:
            return denied
        try:
            a = RecordActivity.objects.get(pk=aid, res_model=res_model(obj), res_id=str(obj.pk), done_at__isnull=True)
        except RecordActivity.DoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        if request.method == "DELETE":
            a.delete()
        elif request.method == "POST":
            a.done_at, a.done_by = timezone.now(), request.user
            a.feedback = str(_body(request).get("feedback", ""))[:4000]
            a.save(update_fields=["done_at", "done_by", "feedback"])
            text = f"✓ {a.get_kind_display()} : {a.summary}" + (f"\n{a.feedback}" if a.feedback else "")
            RecordMessage.objects.create(entity_id=obj.entity_id, res_model=a.res_model, res_id=a.res_id,
                                         author=request.user, body=text, kind=RecordMessage.Kind.NOTE)
        else:
            return JsonResponse({"message": "Method not allowed"}, status=405)
        return JsonResponse(_thread(obj, request.user))

    def attachments(request, pk):
        obj, denied = record(request, pk)
        if denied:
            return denied
        if request.method != "POST":
            return JsonResponse({"message": "Method not allowed"}, status=405)
        f = request.FILES.get("file")
        if not f:
            return _bad("file", _("Choose a file."))
        if f.size > MAX_FILE:
            return _bad("file", _("The file is larger than 25 MB."))
        name = f.name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1][:200]
        mime = (f.content_type or mimetypes.guess_type(name)[0] or "")[:120]
        att = RecordAttachment(entity_id=obj.entity_id, res_model=res_model(obj), res_id=str(obj.pk), name=name,
                               size=f.size, uploaded_by=request.user, mime=mime)
        from omni import storage
        space, provider = storage.for_app(obj.entity_id, obj._meta.app_label.removeprefix("omni_"), "attachments")
        if space is None:
            att.file = f  # no space configured: the server disk, as before
        else:
            import uuid
            try:
                att.storage_ref = provider.save(f"attachments/{obj.entity_id}/{uuid.uuid4().hex}", f, f.size, mime)
            except storage.StorageError as e:
                return _bad("file", str(e))
            att.where = storage.space_ref(space)
        att.save()
        if getattr(obj, "has_digital_copy", None) is False:  # e.g. a mail: it now has its digital copy
            type(obj).objects.filter(pk=obj.pk).update(has_digital_copy=True)
        follow(obj, request.user.pk)
        return JsonResponse(_thread(obj, request.user), status=201)

    def attachment(request, pk, aid):
        obj, denied = record(request, pk)
        if denied:
            return denied
        try:
            a = RecordAttachment.objects.get(pk=aid, res_model=res_model(obj), res_id=str(obj.pk))
        except RecordAttachment.DoesNotExist:
            return JsonResponse({"message": "Not found"}, status=404)
        if request.method == "GET":
            if a.where:
                from django.http import StreamingHttpResponse
                from django.utils.http import content_disposition_header

                from omni import storage
                try:
                    chunks = storage.from_ref(a.where, obj.entity_id).open(a.storage_ref)
                except storage.StorageError as e:
                    return JsonResponse({"message": str(e)}, status=502)
                resp = StreamingHttpResponse(chunks, content_type=a.mime or "application/octet-stream")
                resp["Content-Disposition"] = content_disposition_header(True, a.name)
                return resp
            return FileResponse(a.file.open("rb"), as_attachment=True, filename=a.name,
                                content_type=a.mime or "application/octet-stream")
        if request.method == "DELETE":
            if a.uploaded_by_id != request.user.pk:
                return JsonResponse({"message": _("Only the person who added the file can remove it.")}, status=403)
            if a.where:
                from omni import storage
                try:
                    storage.from_ref(a.where, obj.entity_id).delete(a.storage_ref)
                except storage.StorageError:
                    pass  # the record goes; an orphan object at the provider is harmless
            else:
                a.file.delete(save=False)
            a.delete()
            return JsonResponse(_thread(obj, request.user))
        return JsonResponse({"message": "Method not allowed"}, status=405)

    return [
        path(f"{endpoint}/<str:pk>/thread", csrf_exempt(thread)),
        path(f"{endpoint}/<str:pk>/follow", csrf_exempt(follow_view)),
        path(f"{endpoint}/<str:pk>/activities", csrf_exempt(activities)),
        path(f"{endpoint}/<str:pk>/activities/<int:aid>/done", csrf_exempt(activity_done)),
        path(f"{endpoint}/<str:pk>/attachments", csrf_exempt(attachments)),
        path(f"{endpoint}/<str:pk>/attachments/<int:aid>", csrf_exempt(attachment)),
    ]


# Where each record lives on screen, to link « my activities » back to it: {res_model: endpoint}.
ENDPOINTS: dict[str, str] = {}


@csrf_exempt
def my_activities(request):
    from omni.api import _auth
    if denied := _auth(request):
        return denied
    qs = (RecordActivity.objects.filter(assignee=request.user, done_at__isnull=True,
                                        entity__in=accessible_entities(request.user))
          .select_related("assignee").order_by("due_date", "id"))
    if eid := request.GET.get("entity"):
        qs = qs.filter(entity_id=eid)
    data = [{**_activity(a), "endpoint": ENDPOINTS.get(a.res_model, "")} for a in qs[:200]]
    return JsonResponse({"data": data, "total": len(data)})


@csrf_exempt
def colleagues(request):
    """People of an entity the user can reach (universal picker): `entity`, `q`, `starts`, limit/offset."""
    from django.db.models import Q

    from omni.api import _auth
    if denied := _auth(request):
        return denied
    try:
        eid = int(request.GET.get("entity", ""))
    except ValueError:
        return JsonResponse({"message": "entity is required"}, status=400)
    if not accessible_entities(request.user).filter(pk=eid).exists():
        return JsonResponse({"message": "Not found"}, status=404)
    qs = entity_members(eid)
    if q := request.GET.get("q", "").strip():
        qs = qs.filter(Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(username__icontains=q)
                       | Q(email__icontains=q))
    if starts := request.GET.get("starts", "").strip()[:1]:
        qs = qs.filter(Q(first_name__istartswith=starts) | Q(first_name="", username__istartswith=starts))
    limit = min(int(request.GET.get("limit", 12) or 12), 200)
    offset = max(int(request.GET.get("offset", 0) or 0), 0)
    data = [{"id": u.pk, "name": _name(u)} for u in qs[offset:offset + limit]]
    return JsonResponse({"data": data, "total": qs.count(), "limit": limit, "offset": offset})
