from django.http import JsonResponse
from django.urls import path

from omni.api import _auth
from omni.vertical import VResource, _error, side_menu

from . import services as s
from .models import Author, Book, BookAuthor, Genre, Publisher, SchoolLevel, SchoolList, SchoolListItem
from .workflows import list_flow

M = "bookstore"
R = []
REF = ["id", "entity_id", "code", "name", "order", "is_active"]


def res(**kw):
    kw.setdefault("filters", set())
    R.append(VResource(module=M, **kw))


res(model=Genre, endpoint=f"{M}/genres", label="Genres", fields=REF, writable=REF[2:], ordering="order")
res(model=SchoolLevel, endpoint=f"{M}/levels", label="Classes", fields=REF, writable=REF[2:], ordering="order")
res(
    model=Book,
    endpoint=f"{M}/books",
    label="Livres",
    group="Catalogue",
    validate=s.validate_book,
    fields=[
        "id",
        "entity_id",
        "product_id",
        "isbn",
        "title",
        "subtitle",
        "publisher_id",
        "collection",
        "year",
        "edition",
        "language",
        "pages",
        "genre_id",
        "level_id",
        "on_consignment",
    ],
    writable=[
        "product_id",
        "isbn",
        "title",
        "subtitle",
        "publisher_id",
        "collection",
        "year",
        "edition",
        "language",
        "pages",
        "genre_id",
        "level_id",
        "on_consignment",
    ],
    filters={"isbn", "genre_id", "level_id"},
    ordering="title",
)
res(
    model=BookAuthor,
    endpoint=f"{M}/book-authors",
    label="Auteurs des livres",
    group="Catalogue",
    fields=["id", "entity_id", "book_id", "author_id", "role"],
    writable=["book_id", "author_id", "role"],
)
res(
    model=Author,
    endpoint=f"{M}/authors",
    label="Auteurs",
    group="Catalogue",
    fields=["id", "entity_id", "name", "country", "notes"],
    writable=["name", "country", "notes"],
    ordering="name",
)
res(
    model=Publisher,
    endpoint=f"{M}/publishers",
    label="Éditeurs",
    group="Catalogue",
    fields=["id", "entity_id", "name", "country", "isbn_prefix", "supplier_id"],
    writable=["name", "country", "isbn_prefix", "supplier_id"],
    ordering="name",
)
res(
    model=SchoolList,
    endpoint=f"{M}/school-lists",
    label="Listes scolaires",
    group="Rentrée scolaire",
    workflow=list_flow,
    fields=["id", "entity_id", "school_id", "level_id", "school_year", "notes", "status"],
    writable=["school_id", "level_id", "school_year", "notes"],
    filters={"school_year"},
    actions={"total": s.list_total, "sell": s.sell_list},
    action_states={"sell": ["published"]},
    action_perms=(),
)
res(
    model=SchoolListItem,
    endpoint=f"{M}/school-list-items",
    label="Articles des listes",
    group="Rentrée scolaire",
    fields=["id", "entity_id", "list_id", "product_id", "packaging_id", "quantity", "optional", "note"],
    writable=["list_id", "product_id", "packaging_id", "quantity", "optional", "note"],
)


def isbn(request, code):
    """GET /api/v1/bookstore/isbn/<code>?entity= — the book of an ISBN (scan at the counter)."""
    if denied := _auth(request):
        return denied
    try:
        from omni.core.permissions import ensure_perm

        eid = int(request.GET["entity"])
        ensure_perm(request.user, f"{M}.view_book", entity_id=eid)
        b = s.by_isbn(eid, code)
        if b is None:
            return JsonResponse({"message": "Not found"}, status=404)
        return JsonResponse(
            {
                "id": b.pk,
                "title": b.title,
                "isbn": b.isbn,
                "product_id": b.product_id,
                "price": str(b.product.sale_price),
            }
        )
    except (KeyError, ValueError):
        return JsonResponse({"message": "entity is required"}, status=400)
    except Exception as exc:  # noqa: BLE001
        return _error(exc)


urlpatterns = [path(f"{M}/isbn/<str:code>", isbn), *[u for r in R for u in r.urls()]]

from . import dashboard  # noqa: E402,F401

side_menu(M, "books", "school-lists")
