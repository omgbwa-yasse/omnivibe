/** Rules attached to ranges of a sheet: conditional formats, data validation, striped tables, groups, protection. */
import { inside, parseRange, shiftFormula, type Range } from "./address";
import { fromSerial, isDateFormat } from "./format";
import { compare, FormulaError, type Value } from "./formula";
import type { Sheet, Style, Workbook } from "./model";

type Ranged = { id: string; range: string };
export const CF_KINDS = [
  "gt", "lt", "ge", "le", "eq", "ne", "between", "text", "notext", "starts", "ends", "empty", "filled",
  "dup", "unique", "today", "before", "after", "top", "bottom", "formula", "scale",
] as const; // prettier-ignore
export type CfKind = (typeof CF_KINDS)[number];
/** `a` and `b` are the compared values; for a colour scale, the colours of the lowest and highest numbers. */
export type Cf = Ranged & { kind: CfKind; a?: string; b?: string; bg?: string; color?: string; bold?: boolean };
export const DV_KINDS = ["list", "check", "number", "integer", "date", "email", "url", "length"] as const;
export type DvKind = (typeof DV_KINDS)[number];
/** `list` holds the choices, or a range of cells (« A1:A9 »). `a` and `b` are the limits. */
export type Dv = Ranged & { kind: DvKind; list?: string[]; a?: number; b?: number; strict?: boolean; help?: string };
export type Band = Ranged & { color: string; head?: boolean };
export type Group = Ranged & { axis: "r" | "c"; closed?: boolean };
export type Protect = Ranged & { by: string; note?: string };
export type Rules = { cf: Cf[]; dv: Dv[]; bands: Band[]; groups: Group[]; protect: Protect[] };
export const RULES = ["cf", "dv", "bands", "groups", "protect"] as const;

const ranges = new Map<string, Range | null>();
export function zoneOf(x: Ranged): Range | null {
  let r = ranges.get(x.range);
  if (r === undefined) {
    if (ranges.size > 5000) ranges.clear();
    ranges.set(x.range, (r = parseRange(x.range)));
  }
  return r;
}
export const at = <T extends Ranged>(list: T[], r: number, c: number): T | undefined =>
  list.find((x) => {
    const z = zoneOf(x);
    return z && inside(z, r, c);
  });

/** Number written by a person in a rule: « 1 500,5 ». */
const toNumber = (s: string | undefined) => {
  const n = Number((s ?? "").replace(/[\s\u00a0\u202f]/g, "").replace(",", "."));
  return s?.trim() && Number.isFinite(n) ? n : null;
};

/** Text or number typed in a rule, or the result of a formula relative to the first cell of the range. */
function operand(book: Workbook, s: Sheet, raw: string | undefined, z: Range, r: number, c: number): Value {
  if (raw?.startsWith("=")) return book.evaluate(s, shiftFormula(raw, r - z.r1, c - z.c1), r, c);
  return toNumber(raw) ?? raw ?? "";
}

type Zone = { numbers: number[]; counts: Map<string, number> };
/** Numbers and repeated values of a range, computed once per version of the workbook. */
function facts(book: Workbook, s: Sheet, range: string, z: Range): Zone {
  const key = `${s.id}!${range}`;
  let f = book.facts.get(key) as Zone | undefined;
  if (!f) {
    f = { numbers: [], counts: new Map() };
    const used = s.used();
    for (let r = z.r1; r <= Math.min(z.r2, used.rows - 1); r++)
      for (let c = z.c1; c <= Math.min(z.c2, used.cols - 1); c++) {
        const v = book.value(s, r, c);
        if (typeof v === "number") f.numbers.push(v);
        if (v !== null && !(v instanceof FormulaError)) {
          const k = String(v).toLowerCase();
          f.counts.set(k, (f.counts.get(k) ?? 0) + 1);
        }
      }
    f.numbers.sort((p, q) => p - q);
    book.facts.set(key, f);
  }
  return f;
}

function matches(book: Workbook, s: Sheet, x: Cf, z: Range, r: number, c: number): boolean {
  const v = book.value(s, r, c);
  const blank = v === null || v === "";
  if (x.kind === "empty") return blank;
  if (x.kind === "filled") return !blank;
  if (x.kind === "formula") {
    const ok = book.evaluate(s, shiftFormula(x.a ?? "=FALSE", r - z.r1, c - z.c1), r, c);
    return !(ok instanceof FormulaError) && ok !== null && ok !== "" && ok !== 0 && ok !== false;
  }
  if (blank || v instanceof FormulaError) return false;
  const low = String(v).toLowerCase();
  const text = (x.a ?? "").toLowerCase();
  switch (x.kind) {
    case "text":
      return !!text && low.includes(text);
    case "notext":
      return !low.includes(text);
    case "starts":
      return !!text && low.startsWith(text);
    case "ends":
      return !!text && low.endsWith(text);
    case "dup":
      return (facts(book, s, x.range, z).counts.get(low) ?? 0) > 1;
    case "unique":
      return facts(book, s, x.range, z).counts.get(low) === 1;
    case "top":
    case "bottom": {
      if (typeof v !== "number") return false;
      const l = facts(book, s, x.range, z).numbers;
      const n = Math.max(1, Math.min(l.length, Math.trunc(toNumber(x.a) ?? 10)));
      return x.kind === "top" ? v >= l[l.length - n] : v <= l[n - 1];
    }
    case "today":
    case "before":
    case "after": {
      if (typeof v !== "number" || !isDateFormat(s.cell(r, c)?.s?.fmt ?? "")) return false;
      const now = Math.floor(Number(book.evaluate(s, "=TODAY()", r, c)));
      return x.kind === "today"
        ? Math.floor(v) === now
        : x.kind === "before"
          ? Math.floor(v) < now
          : Math.floor(v) > now;
    }
  }
  const a = operand(book, s, x.a, z, r, c);
  const same = (o: Value) => (typeof o === "string" && typeof v === "string") || typeof o === typeof v;
  if (a instanceof FormulaError || !same(a)) return x.kind === "ne";
  const d = compare(v, a);
  if (x.kind === "between") {
    const b = operand(book, s, x.b, z, r, c);
    return !(b instanceof FormulaError) && same(b) && d >= 0 && compare(v, b) <= 0;
  }
  return { gt: d > 0, lt: d < 0, ge: d >= 0, le: d <= 0, eq: d === 0, ne: d !== 0 }[x.kind as "gt"] ?? false;
}

const HEX = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i;
/** Colour between two others, `t` from 0 to 1. */
export function mix(a: string, b: string, t: number): string {
  const [p, q] = [HEX.exec(a), HEX.exec(b)];
  if (!p || !q) return a;
  return `#${[1, 2, 3]
    .map((i) => Math.round(parseInt(p[i], 16) + (parseInt(q[i], 16) - parseInt(p[i], 16)) * t))
    .map((n) => n.toString(16).padStart(2, "0"))
    .join("")}`;
}
/** Dark or light text, whichever reads best on a background. */
export function ink(bg: string): string {
  const m = HEX.exec(bg);
  if (!m) return "#17202e";
  const [r, g, b] = [1, 2, 3].map((i) => (parseInt(m[i], 16) / 255) ** 2.2);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.3 ? "#17202e" : "#ffffff";
}

/** Style of a cell once the striped tables and the conditional formats are applied. The first matching rule wins. */
export function look(book: Workbook, s: Sheet, r: number, c: number): Style | undefined {
  const own = s.cell(r, c)?.s;
  const { cf, bands } = s.rules;
  if (!cf.length && !bands.length) return own;
  let out = own;
  const band = at(bands, r, c);
  if (band) {
    const n = r - zoneOf(band)!.r1;
    const head = band.head !== false && n === 0;
    if (head) out = { bg: band.color, color: ink(band.color), b: true, ...own };
    else if ((n - (band.head !== false ? 1 : 0)) % 2) out = { bg: mix(band.color, "#ffffff", 0.86), ...own };
  }
  for (const x of cf) {
    const z = zoneOf(x);
    if (!z || !inside(z, r, c)) continue;
    if (x.kind === "scale") {
      const v = book.value(s, r, c);
      const l = facts(book, s, x.range, z).numbers;
      if (typeof v !== "number" || !l.length) continue;
      const span = l[l.length - 1] - l[0];
      const bg = mix(x.a ?? "#ffffff", x.b ?? "#57bb8a", span ? (v - l[0]) / span : 1);
      return { ...out, bg, color: ink(bg) };
    }
    if (matches(book, s, x, z, r, c))
      return {
        ...out,
        ...(x.bg ? { bg: x.bg } : {}),
        ...(x.color ? { color: x.color } : {}),
        ...(x.bold ? { b: true } : {}),
      };
  }
  return out;
}
/** Cells without content that a rule colours anyway. */
export const dressed = (s: Sheet, r: number, c: number) =>
  !!(at(s.rules.cf, r, c) || at(s.rules.bands, r, c) || at(s.rules.dv, r, c));

export function choicesOf(book: Workbook, s: Sheet, x: Dv): string[] {
  const z = x.list?.length === 1 ? parseRange(x.list[0]) : null;
  if (!z) return x.list ?? [];
  const out = new Set<string>();
  const used = s.used();
  for (let r = z.r1; r <= Math.min(z.r2, used.rows - 1); r++)
    for (let c = z.c1; c <= z.c2; c++) {
      const v = book.value(s, r, c);
      if (v !== null && !(v instanceof FormulaError) && v !== "") out.add(String(v));
    }
  return [...out].slice(0, 500);
}
/** Is the value of a cell allowed by its validation rule? Empty cells always are. */
export function valid(book: Workbook, s: Sheet, x: Dv, v: Value): boolean {
  if (v === null || v === "") return true;
  if (v instanceof FormulaError) return false;
  const within = (n: number) => (x.a === undefined || n >= x.a) && (x.b === undefined || n <= x.b);
  switch (x.kind) {
    case "list":
      return choicesOf(book, s, x).includes(String(v));
    case "check":
      return typeof v === "boolean";
    case "number":
      return typeof v === "number" && within(v);
    case "integer":
      return Number.isInteger(v) && within(v as number);
    case "date":
      return typeof v === "number" && !Number.isNaN(fromSerial(v).getTime()) && within(v);
    case "email":
      return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(v));
    case "url":
      return /^https?:\/\/\S+$/i.test(String(v));
    case "length":
      return within(String(v).length);
  }
}
