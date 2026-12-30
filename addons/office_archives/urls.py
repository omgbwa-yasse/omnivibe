"""Route of the add-on, beside those of the office: choices to offer (GET), filing (POST)."""
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils.translation import gettext as _

from modules.office import services as office
from modules.office.urls import _entity, api
from omni.vertical import _body, require

from . import services as s

MAX = 200


@api("GET", "POST")
def archive(request):
    eid, user = _entity(request), request.user
    if request.method == "GET":
        return s.options(user, eid)
    data = _body(request)
    if data.get("folder_id"):
        folder = get_object_or_404(office.visible_folders(user), pk=office._int(data["folder_id"]), entity_id=eid)
        docs = s.inside(folder, user)
    else:
        ids = [office._int(x) for x in data.get("documents") or []]
        docs = list(office.Document.objects.filter(pk__in=ids, entity_id=eid).select_related("folder").order_by("name"))
        docs = [d for d in docs if office.rank(d, user)]
    require(bool(docs), "RG01", _("There is no document to file here."))
    require(len(docs) <= MAX, "RG01", _("File at most %(n)s documents at a time.") % {"n": MAX})
    return {"results": s.file_many(
        docs, user, node_id=office._int(data.get("node_id")), fmt=str(data.get("format") or "pdfa"),
        keep_source=bool(data.get("keep_source")), confidential=bool(data.get("confidential")))}


urlpatterns = [path("office/archive", archive)]
