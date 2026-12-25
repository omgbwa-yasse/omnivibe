"""Compile every locale/*/LC_MESSAGES/django.po to .mo without GNU gettext (uses polib).

Usage: python tools/compilemessages.py
"""
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent
for po_path in ROOT.glob("**/locale/*/LC_MESSAGES/django.po"):
    if ".venv" in po_path.parts or "node_modules" in po_path.parts:
        continue
    po = polib.pofile(str(po_path))
    po.save_as_mofile(str(po_path.with_suffix(".mo")))
    print(f"{po_path.relative_to(ROOT)}: {len(po.translated_entries())} messages")
