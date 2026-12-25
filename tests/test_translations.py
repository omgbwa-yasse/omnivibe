"""Django merges every module's catalogue: one source text can have only one translation.

A text meaning different things in two modules needs its own msgid or a context (pgettext);
otherwise the translation of one module silently replaces the other's.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent


def test_no_text_is_translated_differently_in_two_modules():
    seen: dict[tuple[str | None, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for po_path in ROOT.glob("**/locale/*/LC_MESSAGES/django.po"):
        if ".venv" in po_path.parts or "node_modules" in po_path.parts:
            continue
        lang = po_path.parts[-3]
        for e in polib.pofile(str(po_path)):
            if e.msgstr and not e.obsolete:
                seen[(e.msgctxt, f"{lang}:{e.msgid}")][e.msgstr].add(str(po_path.relative_to(ROOT).parts[:2]))
    conflicts = {k: {s: sorted(m) for s, m in v.items()} for k, v in seen.items() if len(v) > 1}
    assert not conflicts, conflicts


def test_french_catalogues_compile():
    for po_path in ROOT.glob("**/locale/fr/LC_MESSAGES/django.po"):
        if ".venv" in po_path.parts or "node_modules" in po_path.parts:
            continue
        mo = po_path.with_suffix(".mo")
        fresh = mo.exists() and mo.stat().st_mtime >= po_path.stat().st_mtime - 1
        assert fresh, f"run tools/compilemessages.py ({po_path})"
