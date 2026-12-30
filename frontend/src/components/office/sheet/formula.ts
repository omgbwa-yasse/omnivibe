import { colIndex, sheetOf, type Range } from "./address";
import { formatValue, fromSerial, nowSerial, readTyped, toSerial } from "./format";

/**
 * Formula engine of the spreadsheet. Formulas are kept the way the .xlsx format keeps them (English names, commas);
 * `toCanonical` and `toLocal` translate what a French-speaking person types and reads.
 */
export class FormulaError {
  readonly code: string;
  constructor(code: string) {
    this.code = code;
  }
  toString() {
    return this.code;
  }
}
const err = (code: string) => new FormulaError(code);
export type Value = number | string | boolean | null | FormulaError;
type Matrix = Value[][];
type Arg = Value | Matrix;

type Node =
  | { t: "val"; v: Value }
  | { t: "ref"; sheet: string | null; x: Range; one: boolean }
  | { t: "name"; name: string }
  | { t: "fn"; name: string; args: (Node | null)[] }
  | { t: "op"; op: string; a: Node; b: Node }
  | { t: "neg"; a: Node }
  | { t: "pct"; a: Node };

/* ── French names ────────────────────────────────────────────────────────────────────────────────── */
export const FRENCH: Record<string, string> = {
  SOMME: "SUM",
  MOYENNE: "AVERAGE",
  NB: "COUNT",
  NBVAL: "COUNTA",
  "NB.VIDE": "COUNTBLANK",
  "NB.SI": "COUNTIF",
  "NB.SI.ENS": "COUNTIFS",
  "SOMME.SI": "SUMIF",
  "SOMME.SI.ENS": "SUMIFS",
  "MOYENNE.SI": "AVERAGEIF",
  SI: "IF",
  "SI.CONDITIONS": "IFS",
  SIERREUR: "IFERROR",
  ET: "AND",
  OU: "OR",
  NON: "NOT",
  ARRONDI: "ROUND",
  "ARRONDI.SUP": "ROUNDUP",
  "ARRONDI.INF": "ROUNDDOWN",
  ENT: "INT",
  RACINE: "SQRT",
  PUISSANCE: "POWER",
  PRODUIT: "PRODUCT",
  SOMMEPROD: "SUMPRODUCT",
  MEDIANE: "MEDIAN",
  ECARTYPE: "STDEV",
  "GRANDE.VALEUR": "LARGE",
  "PETITE.VALEUR": "SMALL",
  RANG: "RANK",
  RECHERCHEV: "VLOOKUP",
  RECHERCHEH: "HLOOKUP",
  RECHERCHEX: "XLOOKUP",
  EQUIV: "MATCH",
  CONCATENER: "CONCATENATE",
  "JOINDRE.TEXTE": "TEXTJOIN",
  GAUCHE: "LEFT",
  DROITE: "RIGHT",
  STXT: "MID",
  NBCAR: "LEN",
  MAJUSCULE: "UPPER",
  MINUSCULE: "LOWER",
  NOMPROPRE: "PROPER",
  SUPPRESPACE: "TRIM",
  SUBSTITUE: "SUBSTITUTE",
  TROUVE: "FIND",
  CHERCHE: "SEARCH",
  TEXTE: "TEXT",
  CNUM: "VALUE",
  AUJOURDHUI: "TODAY",
  "AUJOURD'HUI": "TODAY",
  MAINTENANT: "NOW",
  ANNEE: "YEAR",
  MOIS: "MONTH",
  JOUR: "DAY",
  JOURSEM: "WEEKDAY",
  JOURS: "DAYS",
  "MOIS.DECALER": "EDATE",
  "FIN.MOIS": "EOMONTH",
  "NB.JOURS.OUVRES": "NETWORKDAYS",
  VPM: "PMT",
  VA: "PV",
  VC: "FV",
  VAN: "NPV",
  TRI: "IRR",
  ESTVIDE: "ISBLANK",
  ESTNUM: "ISNUMBER",
  ESTTEXTE: "ISTEXT",
  ESTERREUR: "ISERROR",
  CHOISIR: "CHOOSE",
  LIGNE: "ROW",
  COLONNE: "COLUMN",
  SIGNE: "SIGN",
  PLAFOND: "CEILING",
  PLANCHER: "FLOOR",
  VRAI: "TRUE",
  FAUX: "FALSE",
  "MOYENNE.SI.ENS": "AVERAGEIFS",
  "MAX.SI.ENS": "MAXIFS",
  "MIN.SI.ENS": "MINIFS",
  "SOUS.TOTAL": "SUBTOTAL",
  "SI.NON.DISP": "IFNA",
  "EST.NON.DISP": "ISNA",
  "SI.MULTIPLE": "SWITCH",
  CAR: "CHAR",
  EPURAGE: "CLEAN",
  REMPLACER: "REPLACE",
  LIEN_HYPERTEXTE: "HYPERLINK",
  ALEA: "RAND",
  "ALEA.ENTRE.BORNES": "RANDBETWEEN",
  ECARTYPEP: "STDEVP",
  "MOYENNE.GEOMETRIQUE": "GEOMEAN",
  "SOMME.CARRES": "SUMSQ",
  CENTILE: "PERCENTILE",
  "COEFFICIENT.CORRELATION": "CORREL",
  TRONQUE: "TRUNC",
  "ARRONDI.AU.MULTIPLE": "MROUND",
  "EST.PAIR": "ISEVEN",
  "EST.IMPAIR": "ISODD",
  PGCD: "GCD",
  PPCM: "LCM",
  HEURE: "HOUR",
  SECONDE: "SECOND",
  TEMPS: "TIME",
  DATEVAL: "DATEVALUE",
  "NO.SEMAINE.ISO": "ISOWEEKNUM",
  "SERIE.JOUR.OUVRE": "WORKDAY",
  "FRACTION.ANNEE": "YEARFRAC",
  NPM: "NPER",
  AMORLIN: "SLN",
  LIGNES: "ROWS",
  COLONNES: "COLUMNS",
};
const ENGLISH = Object.fromEntries(
  Object.entries(FRENCH)
    .filter(([fr]) => fr !== "AUJOURDHUI")
    .map(([fr, en]) => [en, fr]),
);
const flat = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toUpperCase();
const NAME = /"(?:[^"]|"")*"|'(?:[^']|'')+'!|AUJOURD'HUI|[\p{L}_][\p{L}\p{N}_.]*(?:!)?|\d+[.,]\d+|[;,]/giu;

/** What was typed → stored formula. With « ; » in it, a comma between digits is a decimal one. */
export function toCanonical(typed: string): string {
  const french = typed.replace(/"(?:[^"]|"")*"/g, "").includes(";");
  return typed.replace(NAME, (w, at: number) => {
    if (w[0] === '"' || w.endsWith("!")) return w;
    if (w === ";") return ",";
    if (w === ",") return french ? "." : ",";
    if (/^\d/.test(w)) return french ? w.replace(",", ".") : w;
    const key = flat(w);
    const call = typed[at + w.length] === "(";
    if (FRENCH[key] && (call || key === "VRAI" || key === "FAUX")) return FRENCH[key];
    return call || /^[A-Za-z]{1,3}\d+$/.test(w) ? w.toUpperCase() : w;
  });
}

/** Stored formula → what is shown for editing. */
export function toLocal(formula: string, locale: string): string {
  if (locale.startsWith("en")) return formula;
  return formula.replace(NAME, (w, at: number) => {
    if (w[0] === '"' || w.endsWith("!")) return w;
    if (w === ",") return ";";
    if (/^\d/.test(w)) return w.replace(".", ",");
    return (formula[at + w.length] === "(" || w === "TRUE" || w === "FALSE") && ENGLISH[w] ? ENGLISH[w] : w;
  });
}

/* ── Parser ──────────────────────────────────────────────────────────────────────────────────────── */
const TOKEN =
  /\s*(?:("(?:[^"]|"")*")|(\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+)|((?:'(?:[^']|'')+'|[\p{L}_][\p{L}\p{N}_.]*)!)?(\$?[A-Za-z]{1,3}\$?\d{1,7}(?::\$?[A-Za-z]{1,3}\$?\d{1,7})?|\$?[A-Za-z]{1,3}:\$?[A-Za-z]{1,3})(?![\p{L}\p{N}_(.])|(#(?:REF!|N\/A|VALUE!|DIV\/0!|NAME\?|NUM!))|([\p{L}_][\p{L}\p{N}_.]*)|(<=|>=|<>|[-+*/^&=<>(),%{};]))/uy;

type Tok = { k: "str" | "num" | "ref" | "err" | "name" | "op"; s: string; sheet?: string };
export const LAST_ROW = 1_048_575;

function tokens(src: string): Tok[] {
  const out: Tok[] = [];
  TOKEN.lastIndex = 0;
  const end = src.trimEnd().length;
  while (TOKEN.lastIndex < end) {
    const m = TOKEN.exec(src);
    if (!m) throw err("#NAME?");
    if (m[1]) out.push({ k: "str", s: m[1].slice(1, -1).replace(/""/g, '"') });
    else if (m[2]) out.push({ k: "num", s: m[2] });
    else if (m[4]) out.push({ k: "ref", s: m[4], sheet: m[3] });
    else if (m[5]) out.push({ k: "err", s: m[5] });
    else if (m[6]) out.push({ k: "name", s: m[6] });
    else out.push({ k: "op", s: m[7] });
  }
  return out;
}

function refNode(t: Tok): Node {
  const [p, q] = t.s.replace(/\$/g, "").split(":");
  const side = (s: string, last: boolean) => {
    const m = /^([A-Za-z]+)(\d*)$/.exec(s)!;
    return { c: colIndex(m[1]), r: m[2] ? Number(m[2]) - 1 : last ? LAST_ROW : 0 };
  };
  const a = side(p, false);
  const b = q ? side(q, true) : a;
  return {
    t: "ref",
    sheet: sheetOf(t.sheet),
    one: !q,
    x: { r1: Math.min(a.r, b.r), c1: Math.min(a.c, b.c), r2: Math.max(a.r, b.r), c2: Math.max(a.c, b.c) },
  };
}

const LEVELS = [["=", "<>", "<", ">", "<=", ">="], ["&"], ["+", "-"], ["*", "/"], ["^"]];

export function parse(formula: string): Node {
  const list = tokens(formula.replace(/^=/, "").replace(/_xlfn\.(_xlws\.)?/g, ""));
  let i = 0;
  const is = (s: string) => list[i]?.k === "op" && list[i].s === s;
  const eat = (s: string) => {
    if (!is(s)) throw err("#NAME?");
    i++;
  };
  function level(n: number): Node {
    if (n === LEVELS.length) return unary();
    let a = level(n + 1);
    while (list[i]?.k === "op" && LEVELS[n].includes(list[i].s)) {
      const op = list[i++].s;
      a = { t: "op", op, a, b: level(n + 1) };
    }
    return a;
  }
  function unary(): Node {
    if (is("-")) {
      i++;
      return { t: "neg", a: unary() };
    }
    if (is("+")) {
      i++;
      return unary();
    }
    let a = atom();
    while (is("%")) {
      i++;
      a = { t: "pct", a };
    }
    return a;
  }
  function atom(): Node {
    const t = list[i++];
    if (!t) throw err("#NAME?");
    if (t.k === "str") return { t: "val", v: t.s };
    if (t.k === "num") return { t: "val", v: Number(t.s) };
    if (t.k === "err") return { t: "val", v: err(t.s) };
    if (t.k === "ref") return refNode(t);
    if (t.k === "op" && t.s === "(") {
      const a = level(0);
      eat(")");
      return a;
    }
    if (t.k === "name") {
      const name = t.s.toUpperCase();
      if (!is("(")) {
        if (name === "TRUE" || name === "FALSE") return { t: "val", v: name === "TRUE" };
        return { t: "name", name: t.s };
      }
      i++;
      const args: (Node | null)[] = [];
      if (!is(")"))
        for (;;) {
          args.push(is(",") || is(")") ? null : level(0));
          if (!is(",")) break;
          i++;
        }
      eat(")");
      return { t: "fn", name, args };
    }
    throw err("#NAME?");
  }
  const out = level(0);
  if (i < list.length) throw err("#NAME?");
  return out;
}

/* ── Evaluation ──────────────────────────────────────────────────────────────────────────────────── */
export type Book = {
  /** Used size of a sheet, null when it does not exist. */
  size(sheet: string): { rows: number; cols: number } | null;
  value(sheet: string, r: number, c: number): Value;
  /** Cells of a named range, « Feuille 1!B2:B9 ». */
  named?(name: string): string | null;
};
type Env = { book: Book; sheet: string; r: number; c: number };

const isErr = (v: unknown): v is FormulaError => v instanceof FormulaError;
const isMatrix = (v: Arg): v is Matrix => Array.isArray(v);
const one = (v: Arg): Value => (isMatrix(v) ? (v[0]?.[0] ?? null) : v);

function num(v: Arg): number {
  const x = one(v);
  if (isErr(x)) throw x;
  if (x === null || x === "") return 0;
  if (typeof x === "number") return x;
  if (typeof x === "boolean") return x ? 1 : 0;
  const t = readTyped(x, x.includes(",") ? "fr" : "en").v;
  if (typeof t === "number") return t;
  throw err("#VALUE!");
}
function str(v: Arg): string {
  const x = one(v);
  if (isErr(x)) throw x;
  if (x === null) return "";
  if (typeof x === "boolean") return x ? "TRUE" : "FALSE";
  return typeof x === "number" ? String(Number(x.toPrecision(15))) : x;
}
function bool(v: Arg): boolean {
  const x = one(v);
  if (isErr(x)) throw x;
  if (typeof x === "string") {
    if (/^true$/i.test(x)) return true;
    if (/^false$/i.test(x)) return false;
    throw err("#VALUE!");
  }
  return !!x;
}
const all = (args: Arg[]): Value[] => args.flatMap((a) => (isMatrix(a) ? a.flat() : [a]));
/** Numbers of the ranges (texts are ignored there), and of the values given directly (texts are converted). */
function numbers(args: Arg[]): number[] {
  const out: number[] = [];
  for (const a of args) {
    if (isMatrix(a)) {
      for (const v of a.flat()) {
        if (isErr(v)) throw v;
        if (typeof v === "number") out.push(v);
      }
    } else if (a !== null) out.push(num(a));
  }
  return out;
}
const sum = (l: number[]) => l.reduce((a, b) => a + b, 0);
/** Same rank order as spreadsheets: numbers, then texts, then booleans. */
const rank = (v: Value) => (typeof v === "number" ? 0 : typeof v === "string" ? 1 : typeof v === "boolean" ? 2 : 3);
export function compare(a: Value, b: Value): number {
  if (isErr(a)) throw a;
  if (isErr(b)) throw b;
  const fit = (v: Value, w: Value): Value =>
    v !== null ? v : typeof w === "string" ? "" : typeof w === "boolean" ? false : 0;
  const x = fit(a, b);
  const y = fit(b, a);
  if (rank(x) !== rank(y)) return rank(x) - rank(y);
  if (typeof x === "string") return x.localeCompare(y as string, undefined, { sensitivity: "accent" });
  return Number(x) - Number(y);
}

/** Criterion of COUNTIF, SUMIF…: « >10 », « <>x », « abc* ». */
function test(criterion: Arg): (v: Value) => boolean {
  const c = one(criterion);
  if (isErr(c)) throw c;
  if (typeof c !== "string") return (v) => (c === null ? v === null || v === "" : v === c);
  const m = /^(<=|>=|<>|<|>|=)?([\s\S]*)$/.exec(c)!;
  const op = m[1] ?? "=";
  const typed = readTyped(m[2], m[2].includes(",") ? "fr" : "en").v;
  if (typeof typed === "number" && m[2] !== "")
    return (v) => {
      if (typeof v !== "number") return op === "<>";
      return op === "=" ? v === typed : op === "<>" ? v !== typed : ordered(op, v - typed);
    };
  if (op === "=" || op === "<>") {
    const re = new RegExp(
      `^${m[2].replace(/~([*?~])|[.*+?^${}()|[\]\\]/g, (x, e?: string) => (e ? `\\${e}` : x === "*" ? "[\\s\\S]*" : x === "?" ? "[\\s\\S]" : `\\${x}`))}$`,
      "i",
    );
    return (v) =>
      isErr(v) ? false : re.test(v === null ? "" : typeof v === "boolean" ? str(v) : String(v)) === (op === "=");
  }
  return (v) => typeof v === "string" && ordered(op, v.localeCompare(m[2], undefined, { sensitivity: "accent" }));
}
const ordered = (op: string, d: number) => (op === "<" ? d < 0 : op === ">" ? d > 0 : op === "<=" ? d <= 0 : d >= 0);

function matching(args: Arg[], first: number): boolean[] {
  let keep: boolean[] | null = null;
  for (let i = first; i + 1 < args.length; i += 2) {
    const cells = all([args[i]]);
    const ok = test(args[i + 1]);
    if (keep && keep.length !== cells.length) throw err("#VALUE!");
    keep = cells.map((v, k) => (keep ? keep[k] : true) && ok(v));
  }
  if (!keep) throw err("#VALUE!");
  return keep;
}
const picked = (range: Arg, keep: boolean[]) =>
  all([range]).filter((v, i): v is number => {
    if (keep[i] && isErr(v)) throw v;
    return keep[i] && typeof v === "number";
  });

function round(x: number, digits: number, mode: "near" | "up" | "down"): number {
  const p = 10 ** Math.trunc(digits);
  const n = Number((Math.abs(x) * p).toPrecision(15));
  const r = mode === "near" ? Math.round(n) : mode === "up" ? Math.ceil(n) : Math.floor(n);
  return (Math.sign(x) * r) / p;
}
function addMonths(serial: number, months: number, end: boolean): number {
  const d = fromSerial(Math.floor(serial));
  const y = d.getUTCFullYear();
  const m = d.getUTCMonth() + Math.trunc(months);
  const last = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const t = new Date(Date.UTC(y, m, end ? last : Math.min(d.getUTCDate(), last)));
  return toSerial(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate());
}
function position(value: Value, cells: Value[], mode: number): number {
  if (mode === 0) {
    const ok = typeof value === "string" ? test(`=${value}`) : (v: Value) => v === (value ?? 0);
    return cells.findIndex((v) => v !== null && ok(v));
  }
  let found = -1;
  cells.forEach((v, i) => {
    if (v === null || isErr(v) || rank(v) !== rank(value ?? 0)) return;
    const d = compare(v, value);
    if (mode > 0 ? d <= 0 : d >= 0) found = i;
  });
  return found;
}
const need = (i: number) => {
  if (i < 0) throw err("#N/A");
  return i;
};
const loan = (a: Arg[]) => {
  const [rate, n, x, y, due] = [num(a[0]), num(a[1]), num(a[2]), num(a[3] ?? 0), num(a[4] ?? 0) ? 1 : 0];
  return { rate, n, x, y, due, k: (1 + rate) ** n };
};

type Fn = (a: Arg[], env: Env) => Arg;
const F: Record<string, Fn> = {
  SUM: (a) => sum(numbers(a)),
  AVERAGE: (a) => mean(numbers(a)),
  MIN: (a) => Math.min(...few(numbers(a))),
  MAX: (a) => Math.max(...few(numbers(a))),
  COUNT: (a) => all(a).filter((v) => typeof v === "number").length,
  COUNTA: (a) => all(a).filter((v) => v !== null).length,
  COUNTBLANK: (a) => all(a).filter((v) => v === null || v === "").length,
  COUNTIF: (a) => all([a[0]]).filter(test(a[1])).length,
  COUNTIFS: (a) => matching(a, 0).filter(Boolean).length,
  SUMIF: (a) => sum(picked(a[2] ?? a[0], matching(a.slice(0, 2), 0))),
  SUMIFS: (a) => sum(picked(a[0], matching(a, 1))),
  AVERAGEIF: (a) => mean(picked(a[2] ?? a[0], matching(a.slice(0, 2), 0))),
  AND: (a) =>
    all(a)
      .filter((v) => v !== null)
      .every((v) => bool(v)),
  OR: (a) =>
    all(a)
      .filter((v) => v !== null)
      .some((v) => bool(v)),
  NOT: (a) => !bool(a[0]),
  TRUE: () => true,
  FALSE: () => false,
  ROUND: (a) => round(num(a[0]), num(a[1] ?? 0), "near"),
  ROUNDUP: (a) => round(num(a[0]), num(a[1] ?? 0), "up"),
  ROUNDDOWN: (a) => round(num(a[0]), num(a[1] ?? 0), "down"),
  INT: (a) => Math.floor(num(a[0])),
  ABS: (a) => Math.abs(num(a[0])),
  SIGN: (a) => Math.sign(num(a[0])),
  SQRT: (a) => finite(Math.sqrt(num(a[0]))),
  POWER: (a) => finite(num(a[0]) ** num(a[1])),
  EXP: (a) => finite(Math.exp(num(a[0]))),
  LN: (a) => finite(Math.log(num(a[0]))),
  LOG: (a) => finite(Math.log(num(a[0])) / Math.log(a[1] === undefined ? 10 : num(a[1]))),
  LOG10: (a) => finite(Math.log10(num(a[0]))),
  PI: () => Math.PI,
  MOD: (a) => {
    const d = num(a[1]);
    if (!d) throw err("#DIV/0!");
    const n = num(a[0]);
    return n - d * Math.floor(n / d);
  },
  CEILING: (a) => step(num(a[0]), num(a[1] ?? 1), Math.ceil),
  FLOOR: (a) => step(num(a[0]), num(a[1] ?? 1), Math.floor),
  PRODUCT: (a) => numbers(a).reduce((x, y) => x * y, 1),
  SUMPRODUCT: (a) => {
    const lists = a.map((x) => all([x]));
    if (lists.some((l) => l.length !== lists[0].length)) throw err("#VALUE!");
    return sum(
      lists[0].map((_, i) =>
        lists.reduce((p, l) => {
          const v = l[i];
          if (isErr(v)) throw v;
          return p * (typeof v === "number" ? v : 0);
        }, 1),
      ),
    );
  },
  MEDIAN: (a) => {
    const l = some(numbers(a)).sort((x, y) => x - y);
    const m = l.length >> 1;
    return l.length % 2 ? l[m] : (l[m - 1] + l[m]) / 2;
  },
  STDEV: (a) => {
    const l = numbers(a);
    if (l.length < 2) throw err("#DIV/0!");
    const m = mean(l);
    return Math.sqrt(sum(l.map((x) => (x - m) ** 2)) / (l.length - 1));
  },
  LARGE: (a) =>
    nth(
      numbers([a[0]]).sort((x, y) => y - x),
      num(a[1]),
    ),
  SMALL: (a) =>
    nth(
      numbers([a[0]]).sort((x, y) => x - y),
      num(a[1]),
    ),
  RANK: (a) => {
    const n = num(a[0]);
    const l = numbers([a[1]]);
    if (!l.includes(n)) throw err("#N/A");
    return l.filter((v) => (num(a[2] ?? 0) ? v < n : v > n)).length + 1;
  },
  VLOOKUP: (a) => {
    const m = a[1] as Matrix;
    if (!isMatrix(a[1])) throw err("#N/A");
    const c = num(a[2]) - 1;
    if (c < 0) throw err("#VALUE!");
    if (c >= (m[0]?.length ?? 0)) throw err("#REF!");
    return m[
      need(
        position(
          one(a[0]),
          m.map((r) => r[0]),
          a[3] === undefined || bool(a[3]) ? 1 : 0,
        ),
      )
    ][c];
  },
  HLOOKUP: (a) => {
    const m = a[1] as Matrix;
    if (!isMatrix(a[1])) throw err("#N/A");
    const r = num(a[2]) - 1;
    if (r < 0) throw err("#VALUE!");
    if (r >= m.length) throw err("#REF!");
    return m[r][need(position(one(a[0]), m[0], a[3] === undefined || bool(a[3]) ? 1 : 0))];
  },
  XLOOKUP: (a) => {
    const cells = all([a[1]]);
    const i = position(one(a[0]), cells, 0);
    if (i < 0) {
      if (a[3] === undefined || a[3] === null) throw err("#N/A");
      return a[3];
    }
    const out = a[2];
    if (!isMatrix(out)) return out;
    const down = isMatrix(a[1]) && a[1].length > 1;
    return down ? [out[i]] : out.map((r) => [r[i]]);
  },
  INDEX: (a) => {
    const m: Matrix = isMatrix(a[0]) ? a[0] : [[a[0]]];
    let r = num(a[1] ?? 0);
    let c = num(a[2] ?? 0);
    if (a[2] === undefined && m.length === 1) [r, c] = [1, r];
    if (r < 0 || c < 0 || r > m.length || c > m[0].length) throw err("#REF!");
    if (!r && !c) return m;
    if (!r) return m.map((row) => [row[c - 1]]);
    return c ? m[r - 1][c - 1] : m[0].length === 1 ? m[r - 1][0] : [m[r - 1]];
  },
  MATCH: (a) => need(position(one(a[0]), all([a[1]]), a[2] === undefined ? 1 : num(a[2]))) + 1,
  CHOOSE: (a) => {
    const i = Math.trunc(num(a[0]));
    if (i < 1 || i >= a.length) throw err("#VALUE!");
    return a[i];
  },
  CONCATENATE: (a) => a.map(str).join(""),
  CONCAT: (a) => all(a).map(str).join(""),
  TEXTJOIN: (a) =>
    all(a.slice(2))
      .map(str)
      .filter((s) => s || !bool(a[1]))
      .join(str(a[0])),
  LEFT: (a) => str(a[0]).slice(0, count(a[1])),
  RIGHT: (a) => {
    const n = count(a[1]);
    return n ? str(a[0]).slice(-n) : "";
  },
  MID: (a) => {
    const from = num(a[1]);
    if (from < 1 || num(a[2]) < 0) throw err("#VALUE!");
    return str(a[0]).slice(from - 1, from - 1 + num(a[2]));
  },
  LEN: (a) => str(a[0]).length,
  UPPER: (a) => str(a[0]).toUpperCase(),
  LOWER: (a) => str(a[0]).toLowerCase(),
  PROPER: (a) =>
    str(a[0])
      .toLowerCase()
      .replace(/(^|[^\p{L}])(\p{L})/gu, (_, x: string, y: string) => x + y.toUpperCase()),
  TRIM: (a) => str(a[0]).trim().replace(/ +/g, " "),
  SUBSTITUTE: (a) => {
    const [text, old, by] = [str(a[0]), str(a[1]), str(a[2])];
    if (!old) return text;
    if (a[3] === undefined) return text.split(old).join(by);
    let n = 0;
    return text.split(old).reduce((x, y) => x + (++n === num(a[3]) ? by : old) + y);
  },
  FIND: (a) => need2(str(a[1]).indexOf(str(a[0]), num(a[2] ?? 1) - 1)),
  SEARCH: (a) =>
    need2(
      str(a[1])
        .toLowerCase()
        .indexOf(str(a[0]).toLowerCase(), num(a[2] ?? 1) - 1),
    ),
  REPT: (a) => {
    const n = Math.trunc(num(a[1]));
    if (n < 0 || n * str(a[0]).length > 32767) throw err("#VALUE!");
    return str(a[0]).repeat(n);
  },
  TEXT: (a) => {
    const v = one(a[0]);
    return typeof v === "string"
      ? v
      : formatValue(num(v), str(a[1]).replace(/jj/gi, "dd").replace(/aaaa/gi, "yyyy"), "fr");
  },
  VALUE: (a) => num(str(a[0])),
  TODAY: () => Math.floor(nowSerial()),
  NOW: () => nowSerial(),
  DATE: (a) => {
    const t = new Date(Date.UTC(num(a[0]), num(a[1]) - 1, num(a[2])));
    return toSerial(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate());
  },
  YEAR: (a) => fromSerial(num(a[0])).getUTCFullYear(),
  MONTH: (a) => fromSerial(num(a[0])).getUTCMonth() + 1,
  DAY: (a) => fromSerial(num(a[0])).getUTCDate(),
  HOUR: (a) => fromSerial(num(a[0])).getUTCHours(),
  MINUTE: (a) => fromSerial(num(a[0])).getUTCMinutes(),
  WEEKDAY: (a) => {
    const d = fromSerial(num(a[0])).getUTCDay();
    const mode = num(a[1] ?? 1);
    return mode === 2 ? ((d + 6) % 7) + 1 : mode === 3 ? (d + 6) % 7 : d + 1;
  },
  DAYS: (a) => Math.floor(num(a[0])) - Math.floor(num(a[1])),
  EDATE: (a) => addMonths(num(a[0]), num(a[1]), false),
  EOMONTH: (a) => addMonths(num(a[0]), num(a[1]), true),
  DATEDIF: (a) => {
    const [x, y] = [Math.floor(num(a[0])), Math.floor(num(a[1]))];
    if (y < x) throw err("#NUM!");
    const unit = str(a[2]).toUpperCase();
    if (unit === "D") return y - x;
    const [p, q] = [fromSerial(x), fromSerial(y)];
    const months =
      (q.getUTCFullYear() - p.getUTCFullYear()) * 12 +
      q.getUTCMonth() -
      p.getUTCMonth() -
      (q.getUTCDate() < p.getUTCDate() ? 1 : 0);
    if (unit === "M") return months;
    if (unit === "Y") return Math.floor(months / 12);
    if (unit === "YM") return months % 12;
    throw err("#NUM!");
  },
  NETWORKDAYS: (a) => {
    const [x, y] = [Math.floor(num(a[0])), Math.floor(num(a[1]))];
    const off = new Set(a[2] === undefined ? [] : numbers([a[2]]).map(Math.floor));
    if (Math.abs(y - x) > 100_000) throw err("#NUM!");
    let n = 0;
    for (let d = Math.min(x, y); d <= Math.max(x, y); d++) if (fromSerial(d).getUTCDay() % 6 && !off.has(d)) n++;
    return y < x ? -n : n;
  },
  PMT: (a) => {
    const { rate, n, x, y, due, k } = loan(a);
    if (!n) throw err("#NUM!");
    return rate ? (-rate * (x * k + y)) / ((1 + rate * due) * (k - 1)) : -(x + y) / n;
  },
  PV: (a) => {
    const { rate, n, x, y, due, k } = loan(a);
    return rate ? -(y + (x * (1 + rate * due) * (k - 1)) / rate) / k : -(y + x * n);
  },
  FV: (a) => {
    const { rate, n, x, y, due, k } = loan(a);
    return rate ? -(y * k + (x * (1 + rate * due) * (k - 1)) / rate) : -(y + x * n);
  },
  NPV: (a) => sum(numbers(a.slice(1)).map((v, i) => v / (1 + num(a[0])) ** (i + 1))),
  IRR: (a) => {
    const flows = numbers([a[0]]);
    const at = (rate: number) => sum(flows.map((v, i) => v / (1 + rate) ** i));
    let [lo, hi] = [-0.99, 10];
    if (at(lo) * at(hi) > 0) throw err("#NUM!");
    for (let i = 0; i < 200; i++) {
      const mid = (lo + hi) / 2;
      if (at(lo) * at(mid) <= 0) hi = mid;
      else lo = mid;
    }
    return (lo + hi) / 2;
  },
  AVERAGEIFS: (a) => mean(picked(a[0], matching(a, 1))),
  MAXIFS: (a) => Math.max(...few(picked(a[0], matching(a, 1)))),
  MINIFS: (a) => Math.min(...few(picked(a[0], matching(a, 1)))),
  SUBTOTAL: (a, env) => {
    const fn = ["", "AVERAGE", "COUNT", "COUNTA", "MAX", "MIN", "PRODUCT", "STDEV", "STDEVP", "SUM", "VAR", "VARP"][
      num(a[0]) % 100
    ];
    if (!fn) throw err("#VALUE!");
    return F[fn](a.slice(1), env);
  },
  EXACT: (a) => str(a[0]) === str(a[1]),
  CHAR: (a) => String.fromCodePoint(Math.max(1, Math.trunc(num(a[0])))),
  CODE: (a) => str(a[0]).codePointAt(0) ?? 0,
  CLEAN: (a) => str(a[0]).replace(/[\x00-\x1f]/g, ""),
  REPLACE: (a) => {
    const [t, i, n] = [str(a[0]), num(a[1]) - 1, num(a[2])];
    if (i < 0 || n < 0) throw err("#VALUE!");
    return t.slice(0, i) + str(a[3]) + t.slice(i + n);
  },
  T: (a) => (typeof one(a[0]) === "string" ? one(a[0]) : ""),
  N: (a) => (typeof one(a[0]) === "string" ? 0 : num(a[0])),
  HYPERLINK: (a) => (a[1] === undefined ? str(a[0]) : one(a[1])),
  RAND: () => Math.random(),
  RANDBETWEEN: (a) => {
    const [x, y] = [Math.ceil(num(a[0])), Math.floor(num(a[1]))];
    if (y < x) throw err("#NUM!");
    return x + Math.floor(Math.random() * (y - x + 1));
  },
  VAR: (a) => variance(numbers(a), 1),
  VARP: (a) => variance(numbers(a), 0),
  STDEVP: (a) => Math.sqrt(variance(numbers(a), 0)),
  MODE: (a) => {
    const counts = new Map<number, number>();
    for (const n of numbers(a)) counts.set(n, (counts.get(n) ?? 0) + 1);
    const best = Math.max(0, ...counts.values());
    if (best < 2) throw err("#N/A");
    return [...counts].find((x) => x[1] === best)![0];
  },
  GEOMEAN: (a) => finite(Math.exp(mean(numbers(a).map(Math.log)))),
  SUMSQ: (a) => sum(numbers(a).map((n) => n * n)),
  PERCENTILE: (a) => {
    const l = some(numbers([a[0]])).sort((x, y) => x - y);
    const k = num(a[1]);
    if (k < 0 || k > 1) throw err("#NUM!");
    const i = k * (l.length - 1);
    return l[Math.floor(i)] + (l[Math.ceil(i)] - l[Math.floor(i)]) * (i % 1);
  },
  QUARTILE: (a, env) => F.PERCENTILE([a[0], num(a[1]) / 4], env),
  CORREL: (a) => {
    const [x, y] = [all([a[0]]), all([a[1]])];
    if (x.length !== y.length) throw err("#N/A");
    const pairs = x.flatMap((v, i) => (typeof v === "number" && typeof y[i] === "number" ? [[v, y[i] as number]] : []));
    const [p, q] = [mean(pairs.map((k) => k[0])), mean(pairs.map((k) => k[1]))];
    const part = (i: number, m: number) => sum(pairs.map((k) => (k[i] - m) ** 2));
    const d = Math.sqrt(part(0, p) * part(1, q));
    if (!d) throw err("#DIV/0!");
    return sum(pairs.map((k) => (k[0] - p) * (k[1] - q))) / d;
  },
  TRUNC: (a) => round(num(a[0]), num(a[1] ?? 0), "down"),
  MROUND: (a) => step(num(a[0]), num(a[1]), Math.round),
  QUOTIENT: (a) => {
    if (!num(a[1])) throw err("#DIV/0!");
    return Math.trunc(num(a[0]) / num(a[1]));
  },
  ISEVEN: (a) => Math.trunc(num(a[0])) % 2 === 0,
  ISODD: (a) => Math.trunc(num(a[0])) % 2 !== 0,
  GCD: (a) => numbers(a).reduce((x, y) => gcd(x, y), 0),
  LCM: (a) => numbers(a).reduce((x, y) => (x && y ? Math.abs(x * y) / gcd(x, y) : 0), 1),
  FACT: (a) => {
    const n = Math.trunc(num(a[0]));
    if (n < 0 || n > 170) throw err("#NUM!");
    let r = 1;
    for (let i = 2; i <= n; i++) r *= i;
    return r;
  },
  SIN: (a) => Math.sin(num(a[0])),
  COS: (a) => Math.cos(num(a[0])),
  TAN: (a) => Math.tan(num(a[0])),
  ATAN: (a) => Math.atan(num(a[0])),
  DEGREES: (a) => (num(a[0]) * 180) / Math.PI,
  RADIANS: (a) => (num(a[0]) * Math.PI) / 180,
  SECOND: (a) => fromSerial(num(a[0])).getUTCSeconds(),
  TIME: (a) => (num(a[0]) * 3600 + num(a[1]) * 60 + num(a[2] ?? 0)) / 86400,
  DATEVALUE: (a) => Math.floor(num(str(a[0]))),
  ISOWEEKNUM: (a) => {
    const n = Math.floor(num(a[0]));
    const thursday = n + 3 - ((fromSerial(n).getUTCDay() + 6) % 7);
    const year = fromSerial(thursday).getUTCFullYear();
    return Math.floor((thursday - toSerial(year, 1, 1)) / 7) + 1;
  },
  WORKDAY: (a) => {
    let d = Math.floor(num(a[0]));
    let n = Math.trunc(num(a[1]));
    if (Math.abs(n) > 50_000) throw err("#NUM!");
    const off = new Set(a[2] === undefined || a[2] === null ? [] : numbers([a[2]]).map(Math.floor));
    const by = Math.sign(n);
    while (n) {
      d += by;
      if (fromSerial(d).getUTCDay() % 6 && !off.has(d)) n -= by;
    }
    return d;
  },
  YEARFRAC: (a) => Math.abs(num(a[1]) - num(a[0])) / 365.25,
  NPER: (a) => {
    const [rate, pay, now, later] = [num(a[0]), num(a[1]), num(a[2]), num(a[3] ?? 0)];
    if (!rate) return finite(-(now + later) / pay);
    return finite(Math.log((pay - later * rate) / (pay + now * rate)) / Math.log(1 + rate));
  },
  SLN: (a) => finite((num(a[0]) - num(a[1])) / num(a[2])),
  ISBLANK: (a) => one(a[0]) === null,
  ISNUMBER: (a) => typeof one(a[0]) === "number",
  ISTEXT: (a) => typeof one(a[0]) === "string",
};
F["AVERAGE.IFS"] = F.AVERAGEIFS;
F["VAR.S"] = F.VAR;
F["VAR.P"] = F.VARP;
F["STDEV.P"] = F.STDEVP;
F["MODE.SNGL"] = F.MODE;
F["PERCENTILE.INC"] = F.PERCENTILE;
F["QUARTILE.INC"] = F.QUARTILE;
F.STDEVS = F.STDEV;
F["STDEV.S"] = F.STDEV;
F["RANK.EQ"] = F.RANK;

const gcd = (x: number, y: number): number => {
  let [a, b] = [Math.abs(Math.trunc(x)), Math.abs(Math.trunc(y))];
  while (b) [a, b] = [b, a % b];
  return a;
};
function variance(l: number[], less: 0 | 1): number {
  if (l.length <= less) throw err("#DIV/0!");
  const m = mean(l);
  return sum(l.map((x) => (x - m) ** 2)) / (l.length - less);
}
function mean(l: number[]): number {
  if (!l.length) throw err("#DIV/0!");
  return sum(l) / l.length;
}
const few = (l: number[]) =>
  l.length ? (l.length > 50_000 ? [l.reduce((a, b) => Math.min(a, b)), l.reduce((a, b) => Math.max(a, b))] : l) : [0];
function some(l: number[]) {
  if (!l.length) throw err("#NUM!");
  return l;
}
function nth(l: number[], n: number) {
  if (n < 1 || n > l.length) throw err("#NUM!");
  return l[Math.ceil(n) - 1];
}
function finite(n: number) {
  if (!Number.isFinite(n)) throw err("#NUM!");
  return n;
}
const step = (n: number, by: number, fn: (x: number) => number) => (by ? Number((fn(n / by) * by).toPrecision(15)) : 0);
function count(a: Arg | undefined) {
  const n = a === undefined ? 1 : num(a);
  if (n < 0) throw err("#VALUE!");
  return Math.trunc(n);
}
function need2(i: number) {
  if (i < 0) throw err("#VALUE!");
  return i + 1;
}

export const FUNCTIONS = [
  ...Object.keys(F),
  "IF",
  "IFS",
  "IFERROR",
  "IFNA",
  "ISERROR",
  "ISNA",
  "ROW",
  "COLUMN",
  "ROWS",
  "COLUMNS",
  "SWITCH",
].sort();

function evaluate(n: Node, env: Env): Arg {
  switch (n.t) {
    case "val":
      return n.v;
    case "neg":
      return -num(evaluate(n.a, env));
    case "pct":
      return num(evaluate(n.a, env)) / 100;
    case "name": {
      const ref = env.book.named?.(n.name);
      const tree = ref ? parse(ref) : null;
      if (tree?.t !== "ref") throw err("#NAME?");
      return evaluate(tree, env);
    }
    case "ref": {
      const sheet = n.sheet ?? env.sheet;
      const size = env.book.size(sheet);
      if (!size) throw err("#REF!");
      if (n.one) return env.book.value(sheet, n.x.r1, n.x.c1);
      const out: Matrix = [];
      const whole = n.x.r2 === LAST_ROW;
      if (!whole && (n.x.r2 - n.x.r1 + 1) * (n.x.c2 - n.x.c1 + 1) > 2_000_000) throw err("#NUM!");
      for (let r = n.x.r1; r <= Math.min(n.x.r2, whole ? size.rows - 1 : n.x.r2); r++) {
        const row: Value[] = [];
        for (let c = n.x.c1; c <= n.x.c2; c++) row.push(env.book.value(sheet, r, c));
        out.push(row);
      }
      return out;
    }
    case "op": {
      const a = one(evaluate(n.a, env));
      const b = one(evaluate(n.b, env));
      if (n.op === "&") return str(a) + str(b);
      if (LEVELS[0].includes(n.op)) {
        const d = compare(a, b);
        return n.op === "=" ? d === 0 : n.op === "<>" ? d !== 0 : ordered(n.op, d);
      }
      const [x, y] = [num(a), num(b)];
      if (n.op === "/" && !y) throw err("#DIV/0!");
      return finite(n.op === "+" ? x + y : n.op === "-" ? x - y : n.op === "*" ? x * y : n.op === "/" ? x / y : x ** y);
    }
    case "fn": {
      const arg = (i: number): Arg => (n.args[i] ? evaluate(n.args[i], env) : null);
      // These choose which of their arguments they compute.
      if (n.name === "IF")
        return bool(arg(0)) ? (n.args.length > 1 ? arg(1) : true) : n.args.length > 2 ? arg(2) : false;
      if (n.name === "IFS") {
        for (let i = 0; i + 1 < n.args.length; i += 2) if (bool(arg(i))) return arg(i + 1);
        throw err("#N/A");
      }
      if (n.name === "SWITCH") {
        const v = one(arg(0));
        let i = 1;
        for (; i + 1 < n.args.length; i += 2) if (compare(v, one(arg(i))) === 0) return arg(i + 1);
        if (i < n.args.length) return arg(i);
        throw err("#N/A");
      }
      if (["IFERROR", "ISERROR", "IFNA", "ISNA"].includes(n.name)) {
        let v: Arg;
        try {
          v = arg(0);
        } catch (e) {
          if (!isErr(e)) throw e;
          v = e;
        }
        const x = one(v);
        const bad = isErr(x) && (!n.name.endsWith("NA") || x.code === "#N/A");
        return n.name.startsWith("IS") ? bad : bad ? arg(1) : v;
      }
      if (n.name === "ROWS" || n.name === "COLUMNS") {
        const m = arg(0);
        return !isMatrix(m) ? 1 : n.name === "ROWS" ? m.length : (m[0]?.length ?? 0);
      }
      if (n.name === "ROW" || n.name === "COLUMN") {
        const ref = n.args[0];
        if (ref && ref.t !== "ref") throw err("#VALUE!");
        return n.name === "ROW" ? (ref ? ref.x.r1 : env.r) + 1 : (ref ? ref.x.c1 : env.c) + 1;
      }
      const fn = Object.hasOwn(F, n.name) ? F[n.name] : undefined;
      if (!fn) throw err("#NAME?");
      return fn(
        n.args.map((_, i) => arg(i)),
        env,
      );
    }
  }
}

const cache = new Map<string, Node | FormulaError>();
export function compute(formula: string, env: Env): Value {
  let tree = cache.get(formula);
  if (!tree) {
    try {
      tree = parse(formula);
    } catch (e) {
      tree = isErr(e) ? e : err("#NAME?");
    }
    if (cache.size > 20_000) cache.clear();
    cache.set(formula, tree);
  }
  if (isErr(tree)) return tree;
  try {
    const v = one(evaluate(tree, env));
    return v === null ? 0 : v;
  } catch (e) {
    if (isErr(e)) return e;
    if (e instanceof RangeError) return err("#NUM!");
    throw e;
  }
}
