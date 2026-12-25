"""Bounded expression language of Studio formulas, conditions and rule actions (no code execution).

Parsed with `ast` and evaluated from a whitelist: literals, field names, + - * / %, comparisons,
and / or / not, `x if c else y`, and the functions below. No attribute, no subscript, no import,
no lambda, no comprehension: `__class__`, `open()`… are rejected before anything runs.
"""
from __future__ import annotations

import ast
import datetime as dt
import operator
from decimal import Decimal, InvalidOperation

MAX_LENGTH = 500


class ExpressionError(ValueError):
    pass


def _days_between(a, b) -> int:
    return (_date(b) - _date(a)).days


def _date(v) -> dt.date:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(str(v)[:10])


def _round(v, n=0):
    return round(Decimal(str(v)), int(n))


FUNCTIONS = {
    "len": lambda v: len(v or ""), "upper": lambda v: str(v or "").upper(), "lower": lambda v: str(v or "").lower(),
    "concat": lambda *a: "".join("" if x is None else str(x) for x in a), "round": _round,
    "coalesce": lambda *a: next((x for x in a if x not in (None, "")), None),
    "today": lambda: dt.date.today(), "days_between": _days_between,
    "add_days": lambda d, n: _date(d) + dt.timedelta(days=int(n)),
    "number": lambda v: Decimal(str(v or 0)), "text": lambda v: "" if v is None else str(v),
    "min": min, "max": max, "abs": abs,
}
BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
          ast.Mod: operator.mod}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le,
           ast.Gt: operator.gt, ast.GtE: operator.ge, ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}


def parse(source: str) -> ast.Expression:
    if len(source) > MAX_LENGTH:
        raise ExpressionError("expression too long")
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as e:
        raise ExpressionError(f"syntax error: {e.msg}") from None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Attribute, ast.Subscript, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp,
                             ast.GeneratorExp, ast.Starred, ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom)):
            raise ExpressionError(f"not allowed: {type(node).__name__}")
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS):
            raise ExpressionError("unknown function")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            raise ExpressionError("names cannot start with _")
    return tree


def names(source: str) -> set[str]:
    tree = parse(source)
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - calls - {"true", "false", "none"}


def evaluate(source: str, variables: dict):
    return _eval(parse(source).body, variables)


def _num(v):
    if isinstance(v, float):
        return Decimal(str(v))
    return v


def _eval(node, env):  # noqa: C901 — one branch per allowed node type
    if isinstance(node, ast.Constant):
        return _num(node.value)
    if isinstance(node, ast.Name):
        if node.id in {"true", "false", "none"}:
            return {"true": True, "false": False, "none": None}[node.id]
        if node.id not in env:
            raise ExpressionError(f"unknown field: {node.id}")
        return env[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY:
        left, right = _eval(node.left, env), _eval(node.right, env)
        try:
            if isinstance(left, (int, Decimal)) and isinstance(right, (int, Decimal)):
                return BINARY[type(node.op)](Decimal(left), Decimal(right))
            return BINARY[type(node.op)](left, right)
        except (TypeError, ZeroDivisionError, InvalidOperation, ArithmeticError) as e:
            raise ExpressionError(f"calculation error: {e}") from None
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, env)
        if isinstance(node.op, ast.Not):
            return not v
        if isinstance(node.op, ast.USub):
            return -v
    if isinstance(node, ast.BoolOp):
        values = [_eval(v, env) for v in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, env)
        for op, comp in zip(node.ops, node.comparators, strict=True):
            right = _eval(comp, env)
            try:
                if not COMPARE[type(op)](left, right):
                    return False
            except TypeError:
                return False
            left = right
        return True
    if isinstance(node, ast.IfExp):
        return _eval(node.body, env) if _eval(node.test, env) else _eval(node.orelse, env)
    if isinstance(node, ast.Call):
        try:
            return FUNCTIONS[node.func.id](*[_eval(a, env) for a in node.args])
        except ExpressionError:
            raise
        except (TypeError, ValueError, InvalidOperation) as e:
            raise ExpressionError(f"function error: {e}") from None
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_eval(e, env) for e in node.elts]
    raise ExpressionError(f"not allowed: {type(node).__name__}")
