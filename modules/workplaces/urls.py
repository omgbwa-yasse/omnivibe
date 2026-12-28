"""API and generic screens of module 137 (/apps/workplaces); every list is limited to the spaces the user
belongs to (RG05) and to the folders and documents they may see (RG10). Plus the public share link."""

from dataclasses import dataclass

from django.db.models import Q
from django.http import FileResponse, JsonResponse
from django.urls import path

from omni.core.permissions import accessible_entities
from omni.vertical import REGISTRY, VResource, _error

from . import (
    dashboard,  # noqa: F401  (indicators)
    i18n,  # noqa: F401  (French labels)
)
from . import services as s
from .models import (
    Activity,
    Bookmark,
    Conversation,
    Document,
    Folder,
    Group,
    GroupMember,
    Invitation,
    Member,
    MembershipRequest,
    Message,
    NodePermission,
    Participant,
    Post,
    SavedSearch,
    ShareLink,
    Topic,
    TopicPost,
    Workplace,
    WorkplaceCategory,
    WorkplaceTemplate,
)
from .workflows import invitation_flow, post_flow, request_flow, workplace_flow

M = "workplaces"
BASE = ["id", "entity_id"]
REF = ["code", "name", "order", "is_active"]
R = []


@dataclass(kw_only=True)
class SpaceResource(VResource):
    """`space` = lookup from the model to its workplace ("" = the workplace itself)."""
    space: str | None = "workplace"
    or_mine: bool = False          # also the rows addressed to the user (invitations, requests)

    def queryset(self, request):
        qs = super().queryset(request)
        if self.space is None:
            return qs
        user = request.user
        ids = list(accessible_entities(user).values_list("id", flat=True))
        if self.space == "":
            return qs.filter(pk__in=s.visible_workplaces(user, ids).values("pk"))
        cond = Q(**{f"{self.space}__in": s.member_workplaces(user, ids)})
        qs = qs.filter(cond | Q(user=user) if self.or_mine else cond)
        if self.model in (Folder, Document):
            qs = s.visible_nodes(qs, user, self.model)
        return qs


def res(model, slug, label, group, fields, writable=(), space="workplace", **kw):
    kw.setdefault("filters", set())
    R.append(SpaceResource(model=model, endpoint=f"{M}/{slug}", module=M, label=label, group=group,
                           fields=[*BASE, *fields], writable=list(writable), space=space, **kw))


SPACE, PEOPLE, FILES, TALK, REFS = "Espaces", "Membres", "Documents", "Échanges", "Référentiels"

WP_W = ["name", "description", "category_id", "template_id", "icon", "color", "visibility",
        "allow_external_sharing", "default_role", "max_members", "max_storage_mb", "start_date", "end_date"]
res(Workplace, "workplaces", "Espaces de travail", SPACE,
    ["number", *WP_W, "owner_id", "storage_used", "status", "status_reason"], WP_W, space="",
    workflow=workplace_flow, validate=s.validate_workplace, before_save=s.workplace_rules, ordering="name",
    numbering={"setting": "numbering.pattern", "name": "workplace"},
    filters={"status", "category_id", "visibility", "owner_id"},
    actions={"transfer_ownership": s.transfer_ownership}, action_perms=("view_all",))
res(Activity, "activity", "Fil d'activité", SPACE, ["workplace_id", "user_id", "kind", "subject_type",
                                                      "subject_id", "description", "at"], [], ordering="-at",
    filters={"workplace_id", "kind", "user_id"})

MEM_W = ["workplace_id", "user_id", "role", "can_invite", "can_share", "can_delete", "notify_new_content",
         "notify_mentions", "is_active"]
res(Member, "members", "Membres", PEOPLE, [*MEM_W, "joined_at", "last_activity_at"], MEM_W,
    before_save=s.member_rules, filters={"workplace_id", "user_id", "role", "is_active"})
res(Group, "groups", "Groupes", PEOPLE, ["workplace_id", "name", "description", "role"],
    ["workplace_id", "name", "description", "role"], before_save=s.group_rules, filters={"workplace_id"})
res(GroupMember, "group-members", "Membres des groupes", PEOPLE, ["group_id", "member_id"], ["group_id", "member_id"],
    space="group__workplace", validate=s.validate_group_member, before_save=s.group_rules,
    filters={"group_id", "member_id"})
INV_W = ["workplace_id", "user_id", "email", "role", "message"]
res(Invitation, "invitations", "Invitations", PEOPLE, [*INV_W, "expires_at", "status", "status_reason",
                                                         "answered_at"], INV_W, or_mine=True,
    workflow=invitation_flow, before_save=s.invitation_rules, filters={"workplace_id", "user_id", "status"})
res(MembershipRequest, "requests", "Demandes d'adhésion", PEOPLE,
    ["workplace_id", "user_id", "message", "status", "status_reason", "reviewed_at"], ["workplace_id", "message"],
    or_mine=True, workflow=request_flow, before_save=s.request_rules, filters={"workplace_id", "status", "user_id"})

res(Folder, "folders", "Dossiers", FILES, ["workplace_id", "parent_id", "name", "restricted"],
    ["workplace_id", "parent_id", "name"], before_save=s.folder_rules, ordering="name",
    filters={"workplace_id", "parent_id", "name"})
DOC_W = ["workplace_id", "folder_id", "name", "description", "file"]
res(Document, "documents", "Documents", FILES,
    [*DOC_W, "mime_type", "size", "sha256", "version", "previous_id", "is_current", "locked_by_id", "locked_at",
     "restricted", "downloads"], DOC_W, before_save=s.document_rules, ordering="name",
    filters={"workplace_id", "folder_id", "is_current", "name", "locked_by_id"},
    actions={"checkout": s.checkout, "checkin": s.checkin, "trash": s.trash, "restore_document": s.restore,
             "share": s.share})
GR_W = ["workplace_id", "folder_id", "document_id", "member_id", "group_id", "can_edit", "can_delete", "can_share"]
res(NodePermission, "access-rights", "Droits d'accès", FILES, GR_W, GR_W, before_save=s.grant_rules,
    filters={"workplace_id", "folder_id", "document_id"})
res(ShareLink, "share-links", "Liens de partage", FILES,
    ["workplace_id", "document_id", "label", "can_download", "expires_at", "revoked_at", "uses"], [],
    filters={"workplace_id", "document_id"}, actions={"revoke": s.revoke})
res(Bookmark, "bookmarks", "Favoris", FILES, ["workplace_id", "user_id", "document_id", "folder_id", "note"],
    ["workplace_id", "document_id", "folder_id", "note"], before_save=s.personal_rules,
    filters={"workplace_id", "user_id"})
res(SavedSearch, "saved-searches", "Recherches enregistrées", FILES, ["workplace_id", "user_id", "name", "query"],
    ["workplace_id", "name", "query"], before_save=s.personal_rules, filters={"workplace_id", "user_id"})

res(Conversation, "conversations", "Conversations", TALK, ["workplace_id", "kind", "name", "description"],
    ["workplace_id", "kind", "name", "description"], before_save=s.conversation_rules,
    filters={"workplace_id", "kind"})
res(Participant, "participants", "Participants", TALK, ["conversation_id", "user_id", "last_read_at"],
    ["conversation_id", "user_id"], space="conversation__workplace", before_save=s.participant_rules,
    filters={"conversation_id", "user_id"})
res(Message, "messages", "Messages", TALK, ["conversation_id", "author_id", "body", "attachment", "mentions",
                                              "edited_at", "created_at"], ["conversation_id", "body", "attachment"],
    space="conversation__workplace", before_save=s.message_rules, ordering="id",
    filters={"conversation_id", "author_id"})
res(Topic, "topics", "Forum", TALK, ["workplace_id", "title", "body", "author_id", "is_pinned", "is_locked"],
    ["workplace_id", "title", "body", "is_pinned", "is_locked"], before_save=s.topic_rules,
    filters={"workplace_id", "is_pinned"})
res(TopicPost, "topic-posts", "Réponses du forum", TALK, ["topic_id", "author_id", "body", "created_at"],
    ["topic_id", "body"], space="topic__workplace", before_save=s.topic_post_rules, ordering="id",
    filters={"topic_id"})
res(Post, "posts", "Actualités", TALK, ["workplace_id", "title", "body", "author_id", "status", "status_reason",
                                         "published_at"], ["workplace_id", "title", "body"], workflow=post_flow,
    before_save=s.post_rules, filters={"workplace_id", "status"})

res(WorkplaceCategory, "categories", "Catégories d'espaces", REFS, [*REF, "icon", "color"],
    [*REF, "icon", "color"], space=None, ordering="order")
TPL_W = [*REF, "description", "category_id", "folders", "default_role", "max_members", "max_storage_mb"]
res(WorkplaceTemplate, "templates", "Modèles d'espaces", REFS, [*TPL_W, "usage_count"], TPL_W, space=None,
    ordering="order")


def shared_view(request, token: str):
    """Public download of a shared document (RG09)."""
    try:
        link = s.open_link(token)
    except Exception as e:                           # noqa: BLE001
        return _error(e) if not hasattr(e, "message_dict") else JsonResponse(
            {"message": "Ce lien n'est plus valable."}, status=404)
    d = link.document
    if not link.can_download:
        return JsonResponse({"name": d.name, "size": d.size, "type": d.mime_type, "version": d.version})
    return FileResponse(d.file.open("rb"), as_attachment=True, filename=d.file.name.rsplit("/", 1)[-1])


urlpatterns = [path(f"{M}/shared/<str:token>", shared_view)] + [u for r in R for u in r.urls()]
assert [r.endpoint for r in REGISTRY[M]] == [r.endpoint for r in R]

# Work lists kept in the menu although they belong to a parent record.
from omni.vertical import show_in_menu  # noqa: E402

show_in_menu(M, "requests")

# Side menu (docs/menu-lateral.md): the daily lists first.
from omni.vertical import side_menu  # noqa: E402

side_menu("workplaces", "workplaces", "activity", "documents", "conversations")
