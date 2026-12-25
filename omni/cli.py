"""Commande `omni` : contrôles du registre utilisés en local et en CI."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .registry import DependencyError, Graph, ManifestError, discover

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [ROOT / "modules", ROOT / "addons", ROOT / "country_packs"]


def _graph() -> Graph:
    return Graph(discover(*[p for p in SOURCES if p.exists()]))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p =argparse.ArgumentParser(prog="omni")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-deps", help="Cycles et profondeur des dépendances")
    sub.add_parser("list", help="Liste des modules dans l'ordre de chargement")
    tree = sub.add_parser("deps", help="Chaîne complète d'un module")
    tree.add_argument("name")
    args = p.parse_args(argv)

    try:
        g = _graph()
    except (ManifestError, DependencyError) as e:
        print(f"ERREUR : {e}", file=sys.stderr)
        return 1

    if args.cmd == "check-deps":
        problems = g.check()
        for pb in problems:
            print(f"ERREUR : {pb}", file=sys.stderr)
        print(f"{len(g.manifests)} manifestes, {len(problems)} problème(s)")
        return 1 if problems else 0
    if args.cmd == "list":
        for n in g.load_order():
            m = g.manifests[n]
            print(f"{(m.number or ''):>4}  {n:<28} {m.kind:<8} {m.version}")
        return 0
    if args.cmd == "deps":
        print(" → ".join(g.closure(args.name)))
        print(f"profondeur hors noyau : {max(g.depth(args.name) - 1, 0)}")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
