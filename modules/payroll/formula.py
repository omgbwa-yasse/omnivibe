"""Safe expression language of the pay items (F01, RG03, RG04; decision 1 of docs/01b).

The text is parsed by `ast` and evaluated by a small interpreter: only numbers, strings, the names listed in
the context, `+ - * /`, comparisons, `and` / `or` / `not` and a closed list of functions. No Python object,
attribute, subscript, keyword argument or call outside the list is reachable. Arithmetic is Decimal.

Functions: si(cond, a, b), min, max, abs, arrondi(x, n=0), plafond(x, p), base("CODE"), rub("CODE"),
rubp("CODE") (employer amount), const("CODE"), bareme("CODE", x), cumul("CODE") (year to date, closed payslips).
"""
from __future__ import annotations

import ast
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

FUNCTIONS = {"si", "min", "max", "abs", "arrondi", "plafond", "base", "rub", "rubp", "const", "bareme", "cumul"}
REFERENCING = {"base", "rub", "rubp", "const", "bareme", "cumul"}
VARIABLES = {"jours_payes", "jours_periode", "prorata", "heures", "salaire_base", "anciennete_mois", "anciennete_ans",
             "enfants", "categorie", "echelon", "quantite", "taux", "montant", "regime_pf", "classe_at", "mois"}
MAX_LENGTH = 1000
_BIN = (ast.Add, ast.Sub, ast.Mult, ast.Div)
_CMP = (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)


class FormulaError(ValueError):
    pass


@dataclass
class Refs:
    """Codes referenced by an expression, per function (used for RG03: order and existence)."""
    calls: dict[str, set[str]] = field(default_factory=dict)


def parse(text: str) -> ast.Expression:
    if len(text) > MAX_LENGTH:
        raise FormulaError(f"Expression longer than {MAX_LENGTH} characters.")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise FormulaError(f"Syntax error: {exc.msg}.") from None
    refs = Refs()
    _check(tree.body, refs)
    return tree


def references(text: str) -> Refs:
    refs = Refs()
    if text.strip():
        _check(parse(text).body, refs)
    return refs


def _check(node: ast.AST, refs: Refs) -> None:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, int | float | str):
            raise FormulaError("Only numbers and texts are allowed.")
    elif isinstance(node, ast.Name):
        if node.id not in VARIABLES:
            raise FormulaError(f"Unknown variable: {node.id}.")
    elif isinstance(node, ast.BinOp) and isinstance(node.op, _BIN):
        _check(node.left, refs)
        _check(node.right, refs)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd | ast.Not):
        _check(node.operand, refs)
    elif isinstance(node, ast.BoolOp):
        for v in node.values:
            _check(v, refs)
    elif isinstance(node, ast.Compare) and all(isinstance(o, _CMP) for o in node.ops):
        for v in (node.left, *node.comparators):
            _check(v, refs)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS or node.keywords:
            raise FormulaError("Unknown function.")
        name = node.func.id
        if name in REFERENCING:
            if not node.args or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                raise FormulaError(f"{name}() expects a code in quotes as first argument.")
            refs.calls.setdefault(name, set()).add(node.args[0].value)
            rest = node.args[1:]
        else:
            rest = node.args
        for a in rest:
            _check(a, refs)
    else:
        raise FormulaError("Construction not allowed in a formula.")


def D(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        return Decimal(int(value))
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise FormulaError(f"Not a number: {value!r}.") from None


@dataclass
class Context:
    variables: dict[str, object]
    base: Callable[[str], Decimal]
    rub: Callable[[str], Decimal]
    rubp: Callable[[str], Decimal]
    const: Callable[[str], Decimal]
    bareme: Callable[[str, Decimal], Decimal]
    cumul: Callable[[str], Decimal]
    used: dict[str, set[str]] = field(default_factory=dict)


def evaluate(text: str, ctx: Context):
    if not text.strip():
        return None
    return _eval(parse(text).body, ctx)


def _eval(node: ast.AST, ctx: Context):
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else D(node.value)
    if isinstance(node, ast.Name):
        v = ctx.variables.get(node.id, Decimal("0"))
        return v if isinstance(v, str) else D(v)
    if isinstance(node, ast.BinOp):
        a, b = D(_eval(node.left, ctx)), D(_eval(node.right, ctx))
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if b == 0:
            return Decimal("0")                         # division by zero gives 0 (empty base)
        return a / b
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, ctx)
        if isinstance(node.op, ast.Not):
            return not _truthy(v)
        return -D(v) if isinstance(node.op, ast.USub) else D(v)
    if isinstance(node, ast.BoolOp):
        values = [_truthy(_eval(v, ctx)) for v in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, ctx)
        for op, comp in zip(node.ops, node.comparators, strict=True):
            right = _eval(comp, ctx)
            if not _compare(op, left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Call):
        return _call(node, ctx)
    raise FormulaError("Construction not allowed in a formula.")     # pragma: no cover — refused by parse


def _truthy(v) -> bool:
    return bool(v) if isinstance(v, str | bool) else D(v) != 0


def _compare(op, a, b) -> bool:
    if isinstance(a, str) or isinstance(b, str):
        a, b = str(a), str(b)
    else:
        a, b = D(a), D(b)
    return {ast.Eq: a == b, ast.NotEq: a != b}.get(type(op)) if isinstance(op, ast.Eq | ast.NotEq) else {
        ast.Lt: a < b, ast.LtE: a <= b, ast.Gt: a > b, ast.GtE: a >= b}[type(op)]


def _call(node: ast.Call, ctx: Context):
    name = node.func.id                                    # type: ignore[attr-defined]
    if name in REFERENCING:
        code = node.args[0].value                          # type: ignore[attr-defined]
        ctx.used.setdefault(name, set()).add(code)
        if name == "bareme":
            return ctx.bareme(code, D(_eval(node.args[1], ctx)))
        return getattr(ctx, name)(code)
    if name == "si":
        if len(node.args) != 3:
            raise FormulaError("si() expects 3 arguments.")
        return _eval(node.args[1], ctx) if _truthy(_eval(node.args[0], ctx)) else _eval(node.args[2], ctx)
    args = [D(_eval(a, ctx)) for a in node.args]
    if name in ("min", "max"):
        if not args:
            raise FormulaError(f"{name}() expects arguments.")
        return min(args) if name == "min" else max(args)
    if name == "abs":
        return abs(args[0])
    if name == "plafond":
        return min(args[0], args[1])
    # arrondi(x, n): n decimals (negative = tens, hundreds)
    n = int(args[1]) if len(args) > 1 else 0
    return round_to(args[0], n)


def round_to(value: Decimal, decimals: int) -> Decimal:
    q = Decimal(1).scaleb(-decimals)
    return D(value).quantize(q, rounding=ROUND_HALF_UP) if decimals >= 0 else \
        (D(value) / q).quantize(Decimal(1), rounding=ROUND_HALF_UP) * q


CODE = re.compile(r"^[A-Z][A-Z0-9_]{0,29}$")
