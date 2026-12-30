"""Small LaTeX language of the formulas (same as frontend rich/tex.ts): text → tree, used by the PDF and by Word.

Nodes: ("t", text) · ("row", nodes) · ("frac", over, under) · ("sqrt", nodes, degree) · ("sup", node, up, down)."""
from __future__ import annotations

import re


def _table(s: str) -> dict:
    return dict(x.split(":", 1) for x in s.split(" "))


LETTERS = _table("alpha:α beta:β gamma:γ delta:δ epsilon:ε zeta:ζ eta:η theta:θ iota:ι kappa:κ lambda:λ mu:μ nu:ν "
                 "xi:ξ pi:π rho:ρ sigma:σ tau:τ phi:φ chi:χ psi:ψ omega:ω Gamma:Γ Delta:Δ Theta:Θ Lambda:Λ Pi:Π "
                 "Sigma:Σ Phi:Φ Psi:Ψ Omega:Ω infty:∞ partial:∂ nabla:∇ emptyset:∅ ell:ℓ")
SIGNS = _table("times:× div:÷ pm:± cdot:· leq:≤ le:≤ geq:≥ ge:≥ neq:≠ ne:≠ approx:≈ equiv:≡ rightarrow:→ to:→ "
               "leftarrow:← Rightarrow:⇒ in:∈ notin:∉ subset:⊂ cup:∪ cap:∩ forall:∀ exists:∃ sum:∑ prod:∏ int:∫ "
               "ldots:… left: right: quad:\u2003")
NAMES = {v: k for k, v in (LETTERS | SIGNS).items() if v}
BIG = "∑∏∫"
TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\d+(?:[.,]\d+)?|\s+|[^\s]")


class Parser:
    def __init__(self, src: str):
        self.t, self.i = [x for x in TOKEN.findall(src[:2000])], 0

    def peek(self) -> str:
        return self.t[self.i] if self.i < len(self.t) else ""

    def next(self) -> str:
        x = self.peek()
        self.i += 1
        return x

    def blank(self) -> None:
        while self.peek().isspace():
            self.i += 1

    def group(self) -> list:
        self.blank()
        if self.peek() != "{":
            return [self.atom()]
        self.i += 1
        r = self.row("}")
        self.i += 1
        return r

    def raw(self) -> str:
        self.blank()
        if self.peek() != "{":
            return self.next()
        self.i += 1
        out = ""
        while self.peek() and self.peek() != "}":
            out += self.next()
        self.i += 1
        return out

    def atom(self) -> tuple:
        self.blank()
        x = self.next()
        if x == "{":
            r = self.row("}")
            self.i += 1
            return ("row", r)
        if x == "\\frac":
            return ("frac", self.group(), self.group())
        if x == "\\sqrt":
            self.blank()
            n = None
            if self.peek() == "[":
                self.i += 1
                n = self.row("]")
                self.i += 1
            return ("sqrt", self.group(), n)
        if x in ("\\text", "\\mathrm"):
            return ("t", self.raw())
        if x[:1] == "\\" and len(x) > 1:
            return ("t", {**LETTERS, **SIGNS}.get(x[1:], x[1:]))
        return ("t", x)

    def row(self, end: str) -> list:
        out = []
        self.blank()
        while self.peek() and self.peek() != end:
            a, up, down = self.atom(), None, None
            self.blank()
            while self.peek() in ("^", "_"):
                if self.next() == "^":
                    up = self.group()
                else:
                    down = self.group()
                self.blank()
            out.append(("sup", a, up, down) if up or down else a)
        return out
