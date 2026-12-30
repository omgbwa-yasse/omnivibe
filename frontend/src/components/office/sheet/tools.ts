/** Tools of the « Data » menu: duplicates, spaces, split text, statistics, pivot tables. */
import { a1, colName, parseRange, type Range } from "./address";
import { FormulaError, type Value } from "./formula";
import type { Sheet, Workbook } from "./model";
import { shown } from "./view";

const clamp = (s: Sheet, x: Range): Range => {
  const used = s.used();
  return { ...x, r2: Math.min(x.r2, used.rows - 1), c2: Math.min(x.c2, used.cols - 1) };
};

/** Keeps the first of the identical rows of a range; the kept rows move up. Returns how many were removed. */
export function removeDuplicates(book: Workbook, s: Sheet, range: Range, cols: number[], head: boolean): number {
  const x = clamp(s, range);
  const seen = new Set<string>();
  const kept: number[] = [];
  for (let r = x.r1 + (head ? 1 : 0); r <= x.r2; r++) {
    const k = JSON.stringify(
      cols.map((c) =>
        String(book.value(s, r, c) ?? "")
          .trim()
          .toLowerCase(),
      ),
    );
    if (seen.has(k)) continue;
    seen.add(k);
    kept.push(r);
  }
  const first = x.r1 + (head ? 1 : 0);
  const gone = x.r2 - first + 1 - kept.length;
  if (gone > 0) book.keepRows(s, { ...x, r1: first }, kept);
  return Math.max(0, gone);
}

/** Removes the spaces at the ends of the texts and the doubled ones. Returns how many cells changed. */
export function trimSpaces(book: Workbook, s: Sheet, range: Range): number {
  const x = clamp(s, range);
  let n = 0;
  book.change(() => {
    for (let r = x.r1; r <= x.r2; r++)
      for (let c = x.c1; c <= x.c2; c++) {
        const cell = s.cell(r, c);
        if (typeof cell?.v !== "string" || cell.f) continue;
        const v = cell.v.replace(/[ \u00a0]+/g, " ").trim();
        if (v !== cell.v) {
          book.write(s, r, c, { ...cell, v });
          n++;
        }
      }
  });
  return n;
}

const SEPARATORS = [";", "\t", "|", ",", " "];
/** Text of one column cut into several. Without a separator, the most frequent one is used. */
export function splitColumn(book: Workbook, s: Sheet, range: Range, sep: string, locale: string): number {
  const x = clamp(s, range);
  const texts = Array.from({ length: Math.max(0, x.r2 - x.r1 + 1) }, (_, i) => shown(book, s, x.r1 + i, x.c1, locale));
  const by = sep || SEPARATORS.find((p) => texts.some((t) => t.includes(p))) || ",";
  const block = texts.map((t) => (t ? t.split(by).map((p) => p.trim()) : [""]));
  const width = Math.max(1, ...block.map((b) => b.length));
  if (width > 1)
    book.typeBlock(
      s,
      x.r1,
      x.c1,
      block.map((b) => b.concat(Array<string>(width - b.length).fill(""))),
      locale,
    );
  return width;
}

export type ColumnStats = {
  filled: number;
  empty: number;
  unique: number;
  numbers: number;
  sum: number;
  mean: number;
  median: number;
  min: number;
  max: number;
  top: [string, number][];
};
export function columnStats(book: Workbook, s: Sheet, c: number, r1: number, r2: number, locale: string): ColumnStats {
  const nums: number[] = [];
  const counts = new Map<string, number>();
  let empty = 0;
  for (let r = r1; r <= r2; r++) {
    const v = book.value(s, r, c);
    if (v === null || v === "") {
      empty++;
      continue;
    }
    if (typeof v === "number") nums.push(v);
    const t = shown(book, s, r, c, locale);
    counts.set(t, (counts.get(t) ?? 0) + 1);
  }
  nums.sort((a, b) => a - b);
  const sum = nums.reduce((a, b) => a + b, 0);
  const m = nums.length >> 1;
  return {
    filled: r2 - r1 + 1 - empty,
    empty,
    unique: counts.size,
    numbers: nums.length,
    sum,
    mean: nums.length ? sum / nums.length : 0,
    median: nums.length ? (nums.length % 2 ? nums[m] : (nums[m - 1] + nums[m]) / 2) : 0,
    min: nums[0] ?? 0,
    max: nums[nums.length - 1] ?? 0,
    top: [...counts].sort((a, b) => b[1] - a[1]).slice(0, 8),
  };
}

export const PIVOT_FNS = ["sum", "count", "avg", "min", "max"] as const;
/** Columns are counted from the first one of the source range. */
export type Pivot = {
  sheet: string;
  range: string;
  rows: number[];
  cols: number | null;
  value: number;
  fn: (typeof PIVOT_FNS)[number];
};
/** Table computed from a source with titles in its first row: one line per group, one column per value of `cols`. */
export function pivotTable(book: Workbook, p: Pivot, locale: string, total: string): (string | number)[][] | null {
  const s = book.byName(p.sheet);
  const x = s && parseRange(p.range);
  if (!s || !x) return null;
  const z = clamp(s, x);
  const text = (r: number, c: number) => shown(book, s, r, z.c1 + c, locale);
  type Acc = { n: number; filled: number; sum: number; min: number; max: number };
  const cells = new Map<string, Acc>();
  const add = (key: string, v: Value) => {
    const a = cells.get(key) ?? { n: 0, filled: 0, sum: 0, min: Infinity, max: -Infinity };
    if (v !== null && v !== "" && !(v instanceof FormulaError)) a.filled++;
    if (typeof v === "number") {
      a.n++;
      a.sum += v;
      a.min = Math.min(a.min, v);
      a.max = Math.max(a.max, v);
    }
    cells.set(key, a);
  };
  const order = (a: string, b: string) => a.localeCompare(b, locale, { numeric: true });
  const rows = new Map<string, string[]>();
  const cols = new Set<string>();
  for (let r = z.r1 + 1; r <= z.r2; r++) {
    const parts = p.rows.map((c) => text(r, c));
    const col = p.cols === null ? "" : text(r, p.cols);
    if (parts.every((t) => !t) && !col) continue;
    const row = JSON.stringify(parts);
    rows.set(row, parts);
    cols.add(col);
    const v = book.value(s, r, z.c1 + p.value);
    for (const key of [`${row}|${col}`, `${row}|*`, `*|${col}`, "*|*"]) add(key, v);
  }
  const get = (key: string): string | number => {
    const a = cells.get(key);
    if (!a) return "";
    if (p.fn === "count") return a.filled;
    if (!a.n) return "";
    const v = p.fn === "sum" ? a.sum : p.fn === "avg" ? a.sum / a.n : a[p.fn];
    return Number(v.toPrecision(14));
  };
  const heads = [...cols].sort(order);
  const wide = p.cols !== null;
  const title = text(z.r1, p.value) || colName(z.c1 + p.value);
  const lines = [...rows].sort((a, b) => {
    for (let i = 0; i < a[1].length; i++) if (a[1][i] !== b[1][i]) return order(a[1][i], b[1][i]);
    return 0;
  });
  const names = p.rows.map((c) => text(z.r1, c) || colName(z.c1 + c));
  const lead = Math.max(1, p.rows.length);
  const pad = (first: string) => [first, ...Array<string>(lead - 1).fill("")];
  return [
    [...(names.length ? names : [""]), ...(wide ? [...heads, total] : [title])],
    ...lines.map(([key, parts]) => [
      ...(parts.length ? parts : [""]),
      ...(wide ? [...heads.map((h) => get(`${key}|${h}`)), get(`${key}|*`)] : [get(`${key}|*`)]),
    ]),
    ...(p.rows.length
      ? [[...pad(total), ...(wide ? [...heads.map((h) => get(`*|${h}`)), get("*|*")] : [get("*|*")])]]
      : []),
  ];
}

export const validName = (n: string) =>
  /^[\p{L}_][\p{L}\p{N}_.]{0,60}$/u.test(n) && !/^[A-Za-z]{1,3}\d+$/.test(n) && !/^(vrai|faux|true|false)$/i.test(n);
/** Web address held by a cell, as a text or in LIEN_HYPERTEXTE. */
export function linkOf(book: Workbook, s: Sheet, r: number, c: number): string | null {
  const cell = s.cell(r, c);
  if (!cell) return null;
  const m = cell.f && /^=HYPERLINK\(\s*"((?:https?:|mailto:)[^"]+)"/i.exec(cell.f);
  if (m) return m[1];
  const v = book.value(s, r, c);
  const t = typeof v === "string" ? v.trim() : "";
  return /^https?:\/\/\S+$/i.test(t) ? t : /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t) ? `mailto:${t}` : null;
}
export const cellRef = (s: Sheet, r: number, c: number) => `${s.name}!${a1(r, c)}`;
