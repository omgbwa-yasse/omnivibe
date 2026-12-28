"""Idempotent defaults of module 130 (T11): four themes and blog categories."""

from omni.vertical import seed

from .design import THEMES as DESIGN_THEMES
from .models import PostCategory, Theme

THEMES = [
    {"code": "classique", "name": "Classique bleu", "primary_color": "#2563eb", "secondary_color": "#0f172a"},
    {"code": "nature", "name": "Nature", "primary_color": "#15803d", "secondary_color": "#14532d", "font": "Verdana"},
    {
        "code": "elegant",
        "name": "Élégant",
        "primary_color": "#b45309",
        "secondary_color": "#1c1917",
        "font": "Georgia",
        "radius": 2,
    },
    {
        "code": "sombre",
        "name": "Sombre",
        "primary_color": "#8b5cf6",
        "secondary_color": "#f8fafc",
        "background_color": "#0f172a",
        "text_color": "#e2e8f0",
        "radius": 12,
    },
]
THEMES += DESIGN_THEMES
CATEGORIES = [
    ("actualites", "Actualités"),
    ("conseils", "Conseils"),
    ("evenements", "Événements"),
    ("communiques", "Communiqués"),
]


def install(entity) -> int:
    return seed(Theme, entity, THEMES) + seed(PostCategory, entity, [{"code": c, "name": n} for c, n in CATEGORIES])
