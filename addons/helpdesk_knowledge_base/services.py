"""Help articles of the support team; public ones readable without an account."""

from __future__ import annotations

import re
import unicodedata

from django.core.exceptions import ValidationError
from django.db.models import F, Q
from django.utils.text import slugify

from omni.core.permissions import PermissionDenied, has_perm
from omni.core.settings import get_setting

from .models import Article

NAME = "helpdesk_knowledge_base"
STOP = {
    "le",
    "la",
    "les",
    "un",
    "une",
    "des",
    "de",
    "du",
    "et",
    "ou",
    "a",
    "au",
    "aux",
    "en",
    "pour",
    "sur",
    "mon",
    "ma",
    "mes",
    "ne",
    "pas",
    "plus",
    "je",
    "il",
    "est",
    "the",
    "and",
    "to",
    "of",
    "in",
    "my",
    "is",
}


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def save(*, actor, entity_id: int, article: Article | None = None, **d) -> Article:
    if not has_perm(actor, "helpdesk.handle", entity_id=entity_id):
        raise PermissionDenied("helpdesk.handle")
    a = article or Article(entity_id=entity_id)
    for k in ("title", "body", "is_public", "is_published"):
        if k in d:
            setattr(a, k, d[k])
    if "category_id" in d:
        a.category_id = d["category_id"] or None
    a.title, a.body = (a.title or "").strip(), (a.body or "").strip()
    if not a.title or not a.body:
        raise ValidationError({"title": ["Titre et contenu obligatoires."]})
    if not a.slug:
        base, n = slugify(a.title)[:70] or "article", 2
        a.slug = base
        while Article.objects.filter(entity_id=entity_id, slug=a.slug).exclude(pk=a.pk).exists():
            a.slug, n = f"{base}-{n}", n + 1
    a.updated_by = actor
    a.save()
    return a


def search(qs, q: str):
    words = [w for w in re.findall(r"\w{3,}", _norm(q or "")) if w not in STOP]
    if not words:
        return qs
    cond = Q()
    for w in words:
        cond |= Q(title__icontains=w) | Q(body__icontains=w)
    rows = list(qs.filter(cond))

    def score(a):
        t, b = _norm(a.title), _norm(a.body)
        return sum(3 * (w in t) + (w in b) for w in words)

    return sorted(rows, key=score, reverse=True)


def public_qs(entity_id: int):
    if not get_setting(NAME, "public", entity=entity_id):
        return Article.objects.none()
    from omni.core.activation import is_enabled

    if not is_enabled(NAME, entity_id):
        return Article.objects.none()
    return Article.objects.filter(entity_id=entity_id, is_public=True, is_published=True)


def view(a: Article) -> None:
    Article.objects.filter(pk=a.pk).update(views=F("views") + 1)


def vote(a: Article, helpful: bool) -> None:
    Article.objects.filter(pk=a.pk).update(
        **({"helpful": F("helpful") + 1} if helpful else {"not_helpful": F("not_helpful") + 1})
    )


def row(a: Article, full: bool = False) -> dict:
    out = {
        "id": a.pk,
        "slug": a.slug,
        "title": a.title,
        "category": str(a.category) if a.category_id else None,
        "category_id": a.category_id,
        "is_public": a.is_public,
        "is_published": a.is_published,
        "views": a.views,
        "helpful": a.helpful,
        "not_helpful": a.not_helpful,
        "excerpt": re.sub(r"\s+", " ", a.body)[:180],
        "updated_at": a.updated_at.isoformat(),
    }
    if full:
        out["body"] = a.body
    return out
