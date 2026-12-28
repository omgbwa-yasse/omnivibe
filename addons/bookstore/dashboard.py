from omni.vertical import Kpi, dashboard, live

from .models import Book, SchoolList

M = "bookstore"
dashboard(
    M,
    Kpi("books", "Titres au catalogue", lambda e: live(Book, e).count()),
    Kpi("lists", "Listes scolaires publiées", lambda e: live(SchoolList, e, status="published").count()),
)
