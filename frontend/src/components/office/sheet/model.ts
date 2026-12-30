import * as Y from "yjs";

import type { Codec } from "../live";
import {
  a1,
  colIndex,
  colName,
  inside,
  moveFormula,
  moveRange,
  parseA1,
  parseRange,
  rangeName,
  renameInFormula,
  shiftFormula,
  type Range,
} from "./address";
import { readTyped } from "./format";
import { compare, compute, FormulaError, toCanonical, type Book, type Value } from "./formula";
import { at, RULES, zoneOf, type Rules } from "./rules";
import type { Pivot } from "./tools";

export type Style = {
  b?: boolean;
  i?: boolean;
  u?: boolean;
  s?: boolean;
  color?: string;
  bg?: string;
  align?: "left" | "center" | "right";
  fmt?: string;
  wrap?: boolean;
  /** All sides, or some of « t », « r », « b », « l ». */
  border?: boolean | string;
  bc?: string;
  bs?: "thick" | "dash";
  size?: number;
  font?: string;
  va?: "top" | "middle" | "bottom";
  /** Angle of the text, from -90 to 90 degrees. */
  rot?: number;
};
/** `n` is the note of the cell. */
export type CellData = { v?: string | number | boolean | null; f?: string; s?: Style; n?: string };
export type Chart = {
  id: string;
  type: "bar" | "stack" | "hbar" | "line" | "area" | "scatter" | "pie" | "donut";
  title: string;
  range: string;
  x: number;
  y: number;
  w: number;
  h: number;
};
/** Filter of a table: its header row, and the values hidden in each column. */
export type Filter = { row: string; hidden: Record<string, string[]> };
export type FilterView = { id: string; name: string; filter: Filter };
type Merge = { r1: string; c1: string; r2: string; c2: string };

/** Saved form of a sheet (also read and written by Python: addons/office_sheets). */
export type SheetJson = {
  name: string;
  rows: number;
  cols: number;
  cells: Record<string, CellData>;
  widths?: Record<string, number>;
  heights?: Record<string, number>;
  merges?: string[];
  freeze?: { rows: number; cols: number };
  filter?: { row: number; hidden: Record<string, string[]> } | null;
  charts?: Chart[];
  /** Rows and columns hidden by hand. */
  hide?: { rows: number[]; cols: string[] };
  color?: string;
  hidden?: boolean;
  /** Without the lines between the cells. */
  plain?: boolean;
  pivot?: Pivot;
} & Partial<Rules>;
/** `names`: named ranges, « Taux » → « Feuille 1!B2 ». */
export type BookJson = { sheets: SheetJson[]; names?: Record<string, string> };

export const ROW_H = 24;
export const COL_W = 100;
const newId = () => Math.random().toString(36).slice(2, 9);
const key = (r: string, c: string) => `${r}:${c}`;

/**
 * Rows and columns have a fixed identity: two people can type in a row while a third inserts another one above it.
 * Addresses such as « B12 » only exist in the formulas, which are rewritten when rows or columns move.
 */
export class Sheet {
  readonly map: Y.Map<unknown>;
  rows: string[] = [];
  cols: string[] = [];
  private rowAt = new Map<string, number>();
  private colAt = new Map<string, number>();
  rules: Rules = { cf: [], dv: [], bands: [], groups: [], protect: [] };
  /** Rows and columns out of sight: hidden, or inside a closed group. */
  rowOff = new Set<number>();
  colOff = new Set<number>();
  /** Filter of this person only; undefined when the shared one applies. */
  local: Filter | null | undefined;

  constructor(map: Y.Map<unknown>) {
    this.map = map;
    this.index();
  }
  index() {
    this.rows = this.yRows.toArray();
    this.cols = this.yCols.toArray();
    this.rowAt = new Map(this.rows.map((id, i) => [id, i]));
    this.colAt = new Map(this.cols.map((id, i) => [id, i]));
    this.rules = Object.fromEntries(RULES.map((k) => [k, this.map.get(k) ?? []])) as Rules;
    const hide = this.hide;
    this.rowOff = new Set(hide.r.flatMap((id) => this.rowAt.get(id) ?? []));
    this.colOff = new Set(hide.c.flatMap((id) => this.colAt.get(id) ?? []));
    for (const g of this.rules.groups) {
      const z = g.closed ? zoneOf(g) : null;
      if (!z) continue;
      const [set, from, to] = g.axis === "r" ? [this.rowOff, z.r1, z.r2] : [this.colOff, z.c1, z.c2];
      for (let i = from; i <= to; i++) set.add(i);
    }
  }
  get hide(): { r: string[]; c: string[] } {
    return (this.map.get("hide") as { r: string[]; c: string[] }) ?? { r: [], c: [] };
  }
  get color() {
    return this.map.get("color") as string | undefined;
  }
  get hidden() {
    return !!this.map.get("hidden");
  }
  get plain() {
    return !!this.map.get("plain");
  }
  get pivot() {
    return this.map.get("pivot") as Pivot | undefined;
  }
  get views(): FilterView[] {
    return (this.map.get("views") as FilterView[]) ?? [];
  }
  get id() {
    return this.map.get("id") as string;
  }
  get name() {
    return this.map.get("name") as string;
  }
  get yRows() {
    return this.map.get("rows") as Y.Array<string>;
  }
  get yCols() {
    return this.map.get("cols") as Y.Array<string>;
  }
  get cells() {
    return this.map.get("cells") as Y.Map<CellData>;
  }
  get widths() {
    return this.map.get("widths") as Y.Map<number>;
  }
  get heights() {
    return this.map.get("heights") as Y.Map<number>;
  }
  get merges() {
    return this.map.get("merges") as Y.Map<Merge>;
  }
  get charts() {
    return this.map.get("charts") as Y.Map<Chart>;
  }
  get freeze(): { rows: number; cols: number } {
    return (this.map.get("freeze") as { rows: number; cols: number }) ?? { rows: 0, cols: 0 };
  }
  get filter(): Filter | null {
    return this.local !== undefined ? this.local : ((this.map.get("filter") as Filter) ?? null);
  }
  cell(r: number, c: number): CellData | undefined {
    const [x, y] = [this.rows[r], this.cols[c]];
    return x === undefined || y === undefined ? undefined : this.cells.get(key(x, y));
  }
  place(rowId: string, colId: string): { r: number; c: number } | null {
    const [r, c] = [this.rowAt.get(rowId), this.colAt.get(colId)];
    return r === undefined || c === undefined ? null : { r, c };
  }
  width = (c: number) => (this.colOff.has(c) ? 0 : (this.widths.get(this.cols[c]) ?? COL_W));
  height = (r: number) => this.heights.get(this.rows[r]) ?? ROW_H;
  mergeList(): Range[] {
    const out: Range[] = [];
    this.merges.forEach((m) => {
      const a = this.place(m.r1, m.c1);
      const b = this.place(m.r2, m.c2);
      if (a && b) out.push({ r1: a.r, c1: a.c, r2: b.r, c2: b.c });
    });
    return out;
  }
  /** Last row and column that hold something. */
  used(): { rows: number; cols: number } {
    let [rows, cols] = [0, 0];
    this.cells.forEach((v, k) => {
      if (v.v === undefined && !v.f) return;
      const p = this.place(...(k.split(":") as [string, string]));
      if (p) [rows, cols] = [Math.max(rows, p.r + 1), Math.max(cols, p.c + 1)];
    });
    return { rows, cols };
  }
}

function buildSheet(json: SheetJson): Y.Map<unknown> {
  const map = new Y.Map<unknown>();
  const put = <T>(name: string, value: T) => {
    map.set(name, value);
    return value;
  };
  put("id", newId());
  put("name", json.name);
  const rows = Array.from({ length: Math.max(1, json.rows) }, (_, i) => `r${i.toString(36)}`);
  const cols = Array.from({ length: Math.max(1, json.cols) }, (_, i) => `c${i.toString(36)}`);
  put("rows", Y.Array.from(rows));
  put("cols", Y.Array.from(cols));
  const cells = put("cells", new Y.Map<CellData>());
  for (const [at, cell] of Object.entries(json.cells ?? {})) {
    const p = parseA1(at);
    if (p && rows[p.r] && cols[p.c]) cells.set(key(rows[p.r], cols[p.c]), cell);
  }
  const widths = put("widths", new Y.Map<number>());
  for (const [c, w] of Object.entries(json.widths ?? {})) if (cols[colIndex(c)]) widths.set(cols[colIndex(c)], w);
  const heights = put("heights", new Y.Map<number>());
  for (const [r, h] of Object.entries(json.heights ?? {})) if (rows[Number(r) - 1]) heights.set(rows[Number(r) - 1], h);
  const merges = put("merges", new Y.Map<Merge>());
  for (const m of json.merges ?? []) {
    const x = parseRange(m);
    if (x && rows[x.r2] && cols[x.c2])
      merges.set(key(rows[x.r1], cols[x.c1]), { r1: rows[x.r1], c1: cols[x.c1], r2: rows[x.r2], c2: cols[x.c2] });
  }
  put("freeze", json.freeze ?? { rows: 0, cols: 0 });
  if (json.filter && rows[json.filter.row - 1])
    put("filter", {
      row: rows[json.filter.row - 1],
      hidden: Object.fromEntries(Object.entries(json.filter.hidden).map(([c, v]) => [cols[colIndex(c)], v])),
    });
  const charts = put("charts", new Y.Map<Chart>());
  for (const c of json.charts ?? []) charts.set(c.id, c);
  if (json.hide?.rows.length || json.hide?.cols.length)
    put("hide", {
      r: json.hide.rows.flatMap((n) => rows[n - 1] ?? []),
      c: json.hide.cols.flatMap((n) => cols[colIndex(n)] ?? []),
    });
  for (const k of [...RULES, "color", "hidden", "plain", "pivot"] as const) {
    const v = json[k];
    if (Array.isArray(v) ? v.length : v) put(k, v);
  }
  return map;
}

/** The shared workbook: reads, computed values, and every change a person can make. */
export class Workbook {
  readonly sheets: Y.Array<Y.Map<unknown>>;
  undo: Y.UndoManager | null = null;
  version = 0;
  private list: Sheet[] = [];
  private values = new Map<string, Value>();
  private busy = new Set<string>();
  private listeners = new Set<() => void>();
  /** Results kept by the rules until the next change. */
  readonly facts = new Map<string, unknown>();
  /** Person at work here: protected ranges only let their author write. */
  me = "";
  /** Told when a protected cell refuses a change. */
  onRefused: (() => void) | null = null;
  readonly names: Y.Map<string>;
  private readonly doc: Y.Doc;
  private readonly book: Book;

  constructor(doc: Y.Doc) {
    this.doc = doc;
    this.sheets = doc.getArray<Y.Map<unknown>>("sheets");
    this.names = doc.getMap<string>("names");
    this.refresh();
    this.book = {
      size: (name) => {
        const s = this.byName(name);
        return s ? { rows: s.rows.length, cols: s.cols.length } : null;
      },
      value: (name, r, c) => this.value(this.byName(name)!, r, c),
      named: (name) => {
        const low = name.toLowerCase();
        for (const [k, v] of this.names) if (k.toLowerCase() === low) return v;
        return null;
      },
    };
  }
  /** Follow the changes of everyone, and keep one's own to undo them. Returns the way to stop. */
  attach(): () => void {
    this.refresh();
    this.sheets.observeDeep(this.changed);
    this.names.observe(this.changed);
    const undo = new Y.UndoManager([this.sheets, this.names], {
      trackedOrigins: new Set(["user"]),
      captureTimeout: 300,
    });
    this.undo = undo;
    return () => {
      this.sheets.unobserveDeep(this.changed);
      this.names.unobserve(this.changed);
      undo.destroy();
      this.undo = null;
    };
  }
  subscribe = (fn: () => void) => {
    this.listeners.add(fn);
    return () => void this.listeners.delete(fn);
  };
  /** Filter seen by this person only; undefined goes back to the shared one. */
  setLocal(s: Sheet, filter: Filter | null | undefined) {
    s.local = filter;
    this.changed();
  }
  private changed = () => {
    this.refresh();
    this.version++;
    this.listeners.forEach((fn) => fn());
  };
  private refresh() {
    this.values.clear();
    this.facts.clear();
    const old = new Map(this.list.map((s) => [s.map, s]));
    this.list = this.sheets.map((m) => {
      const s = old.get(m);
      if (!s) return new Sheet(m);
      s.index();
      return s;
    });
    const rank = (s: Sheet, i: number) => (s.map.get("rank") as number | undefined) ?? i;
    this.list = this.list
      .map((s, i) => [rank(s, i), s] as const)
      .sort((a, b) => a[0] - b[0])
      .map((x) => x[1]);
  }
  /** Value of a formula placed in a cell, without writing it (rules, previews). */
  evaluate(s: Sheet, f: string, r: number, c: number): Value {
    return compute(f, { book: this.book, sheet: s.name, r, c });
  }
  all = () => this.list;
  byId = (id: string) => this.list.find((s) => s.id === id);
  byName = (name: string) => this.list.find((s) => s.name.toLowerCase() === name.toLowerCase());

  value(s: Sheet, r: number, c: number): Value {
    const cell = s.cell(r, c);
    if (!cell) return null;
    if (!cell.f) return cell.v === undefined || cell.v === "" ? null : cell.v;
    const k = `${s.id}:${r}:${c}`;
    const known = this.values.get(k);
    if (known !== undefined) return known;
    if (this.busy.has(k)) return new FormulaError("#CIRC!");
    this.busy.add(k);
    let v = compute(cell.f, { book: this.book, sheet: s.name, r, c });
    this.busy.delete(k);
    // A function this engine does not know: the value computed by the original software is still true.
    if (
      v instanceof FormulaError &&
      v.code === "#NAME?" &&
      cell.v !== undefined &&
      cell.v !== null &&
      !String(cell.v).startsWith("#")
    )
      v = cell.v;
    this.values.set(k, v);
    return v;
  }

  change(fn: () => void) {
    this.doc.transact(fn, "user");
  }
  private grow(s: Sheet, rows: number, cols: number) {
    const add = (n: number) => Array.from({ length: n }, newId);
    if (rows > s.rows.length) s.yRows.push(add(rows - s.rows.length));
    if (cols > s.cols.length) s.yCols.push(add(cols - s.cols.length));
    s.index();
  }
  /** At least that many rows and columns. */
  addTo = (s: Sheet, rows: number, cols: number) => this.change(() => this.grow(s, rows, cols));
  addRows = (s: Sheet, n: number) => this.change(() => this.grow(s, s.rows.length + n, 0));

  /** Is the cell protected by someone else? */
  lockOf(s: Sheet, r: number, c: number) {
    const x = at(s.rules.protect, r, c);
    return x && x.by !== this.me ? x : null;
  }
  /** Writes a cell as it is. */
  write = (s: Sheet, r: number, c: number, data: CellData) => this.change(() => this.put(s, r, c, data));
  private put(s: Sheet, r: number, c: number, data: CellData) {
    if (this.lockOf(s, r, c)) {
      this.onRefused?.();
      return;
    }
    const k = key(s.rows[r], s.cols[c]);
    // The note stays when the content changes, unless the caller says what it becomes.
    const n = "n" in data ? data.n : s.cells.get(k)?.n;
    const empty = (data.v === undefined || data.v === "" || data.v === null) && !data.f;
    const style =
      data.s && Object.values(data.s).some((x) => x !== undefined && x !== false && x !== "") ? data.s : undefined;
    if (empty && !style && !n) {
      if (s.cells.has(k)) s.cells.delete(k);
    } else
      s.cells.set(k, {
        ...(empty ? {} : data.f ? { f: data.f } : { v: data.v }),
        ...(style ? { s: style } : {}),
        ...(n ? { n } : {}),
      });
  }
  note(s: Sheet, r: number, c: number, n: string) {
    this.write(s, r, c, { ...s.cell(r, c), n: n.trim().slice(0, 2000) || undefined });
  }
  /** Text typed in a cell (value, or formula in French or English). */
  type(s: Sheet, r: number, c: number, raw: string, locale: string) {
    this.change(() => {
      this.grow(s, r + 1, c + 1);
      const old = s.cell(r, c);
      if (raw.startsWith("=") && raw.length > 1) return this.put(s, r, c, { f: toCanonical(raw), s: old?.s });
      const { v, fmt } = old?.s?.fmt === "@" ? { v: raw, fmt: undefined } : readTyped(raw, locale);
      this.put(s, r, c, { v, s: fmt && !old?.s?.fmt ? { ...old?.s, fmt } : old?.s });
    });
  }
  /** Block of texts (paste from another program, table written by the assistant). */
  typeBlock(s: Sheet, r: number, c: number, block: string[][], locale: string) {
    this.change(() => {
      this.grow(s, r + block.length, c + Math.max(...block.map((x) => x.length)));
      block.forEach((row, i) => row.forEach((raw, j) => this.type(s, r + i, c + j, raw, locale)));
    });
  }
  /** Copied cells of this workbook, formulas adjusted to their new place. `size` repeats the block to fill it. */
  pasteCells(
    s: Sheet,
    r: number,
    c: number,
    from: { r: number; c: number; cells: (CellData | null)[][] },
    size?: Range,
  ) {
    const [h, w] = [from.cells.length, from.cells[0].length];
    const rows = size ? Math.max(h, Math.floor((size.r2 - size.r1 + 1) / h) * h) : h;
    const cols = size ? Math.max(w, Math.floor((size.c2 - size.c1 + 1) / w) * w) : w;
    this.change(() => {
      this.grow(s, r + rows, c + cols);
      for (let i = 0; i < rows; i++)
        for (let j = 0; j < cols; j++) {
          const x = from.cells[i % h][j % w];
          const [dr, dc] = [r + i - (from.r + (i % h)), c + j - (from.c + (j % w))];
          this.put(s, r + i, c + j, whole(x?.f ? { ...x, f: shiftFormula(x.f, dr, dc) } : x));
        }
    });
  }
  copyCells(s: Sheet, x: Range): (CellData | null)[][] {
    const out: (CellData | null)[][] = [];
    for (let r = x.r1; r <= x.r2; r++) {
      const row: (CellData | null)[] = [];
      for (let c = x.c1; c <= x.c2; c++) row.push(s.cell(r, c) ?? null);
      out.push(row);
    }
    return out;
  }
  clear(s: Sheet, x: Range) {
    this.change(() => this.each(s, x, (r, c, cell) => cell && this.put(s, r, c, { s: cell.s })));
  }
  /** Keeps some rows of a range, moved up; the end of the range is emptied. */
  keepRows(s: Sheet, x: Range, kept: number[]) {
    const cells = kept.map((r) => this.copyCells(s, { ...x, r1: r, r2: r })[0]);
    this.change(() =>
      this.each(s, x, (r, c) => {
        const k = r - x.r1;
        const cell = cells[k]?.[c - x.c1];
        this.put(s, r, c, whole(cell?.f ? { ...cell, f: shiftFormula(cell.f, r - kept[k], 0) } : cell));
      }),
    );
  }
  /** Lines around or inside a range. */
  border(s: Sheet, x: Range, where: "all" | "none" | "outer" | "top" | "bottom", line: Pick<Style, "bc" | "bs">) {
    this.change(() =>
      this.each(s, x, (r, c, cell) => {
        const old = cell?.s?.border === true ? "trbl" : typeof cell?.s?.border === "string" ? cell.s.border : "";
        const edge =
          (r === x.r1 && (where === "outer" || where === "top") ? "t" : "") +
          (c === x.c2 && where === "outer" ? "r" : "") +
          (r === x.r2 && (where === "outer" || where === "bottom") ? "b" : "") +
          (c === x.c1 && where === "outer" ? "l" : "");
        const sides = [..."trbl"].filter((k) => (old + edge).includes(k)).join("");
        const border =
          where === "all" ? true : where === "none" ? undefined : sides === "trbl" ? true : sides || undefined;
        this.put(s, r, c, {
          ...cell,
          s: { ...cell?.s, border, ...(border ? line : { bc: undefined, bs: undefined }) },
        });
      }),
    );
  }
  style(s: Sheet, x: Range, patch: Style | null) {
    this.change(() =>
      this.each(s, x, (r, c, cell) => this.put(s, r, c, { ...cell, s: patch ? { ...cell?.s, ...patch } : undefined })),
    );
  }
  private each(s: Sheet, x: Range, fn: (r: number, c: number, cell: CellData | undefined) => void) {
    const [r2, c2] = [Math.min(x.r2, s.rows.length - 1), Math.min(x.c2, s.cols.length - 1)];
    for (let r = x.r1; r <= r2; r++) for (let c = x.c1; c <= c2; c++) fn(r, c, s.cell(r, c));
  }

  private rewriteAll(fn: (f: string, own: string) => string) {
    for (const s of this.list)
      s.cells.forEach((cell, k) => {
        if (!cell.f) return;
        const f = fn(cell.f, s.name);
        if (f !== cell.f) s.cells.set(k, { ...cell, f });
      });
    this.names.forEach((ref, name) => {
      const f = fn(ref, "");
      if (f !== ref) this.names.set(name, f);
    });
  }
  /** Insert (`count` > 0) or delete (`count` < 0) rows or columns at `at`. */
  move(s: Sheet, axis: "r" | "c", at: number, count: number) {
    this.change(() => {
      const ids = axis === "r" ? s.yRows : s.yCols;
      if (count < 0 && ids.length + count < 1) return;
      const merges = s.mergeList();
      if (count > 0) ids.insert(at, Array.from({ length: count }, newId));
      else {
        const gone = new Set(ids.slice(at, at - count));
        ids.delete(at, -count);
        s.cells.forEach((_, k) => {
          const [r, c] = k.split(":");
          if (gone.has(axis === "r" ? r : c)) s.cells.delete(k);
        });
      }
      s.index();
      if (count < 0) {
        // Merged zones that lost their first or last row are drawn again on what remains.
        [...s.merges.keys()].forEach((k) => s.merges.delete(k));
        for (const m of merges) {
          const x = moveRange(m, axis, at, count);
          if (x) this.setMerge(s, x);
        }
      }
      this.rewriteAll((f, own) => moveFormula(f, own, s.name, axis, at, count));
      s.charts.forEach((ch, id) => {
        const x = parseRange(ch.range);
        const m = x && moveRange(x, axis, at, count);
        if (!m) s.charts.delete(id);
        else if (rangeName(m) !== ch.range) s.charts.set(id, { ...ch, range: rangeName(m) });
      });
      for (const k of RULES) {
        const old = s.rules[k];
        if (!old.length) continue;
        const next = old.flatMap((q) => {
          if ("axis" in q && q.axis !== axis) return [q];
          const z = zoneOf(q);
          const m = z && moveRange(z, axis, at, count);
          return m ? [{ ...q, range: rangeName(m) }] : [];
        });
        if (JSON.stringify(next) !== JSON.stringify(old)) s.map.set(k, next);
      }
      const fz = s.freeze;
      const n = axis === "r" ? fz.rows : fz.cols;
      if (at < n) s.map.set("freeze", { ...fz, [axis === "r" ? "rows" : "cols"]: Math.max(0, n + count) });
    });
  }
  private setMerge(s: Sheet, x: Range) {
    if (x.r1 === x.r2 && x.c1 === x.c2) return;
    const m = { r1: s.rows[x.r1], c1: s.cols[x.c1], r2: s.rows[x.r2], c2: s.cols[x.c2] };
    s.merges.set(key(m.r1, m.c1), m);
  }
  toggleMerge(s: Sheet, x: Range) {
    this.change(() => {
      const touched = s.mergeList().filter((m) => m.r1 <= x.r2 && m.r2 >= x.r1 && m.c1 <= x.c2 && m.c2 >= x.c1);
      touched.forEach((m) => s.merges.delete(key(s.rows[m.r1], s.cols[m.c1])));
      if (touched.some((m) => rangeName(m) === rangeName(x) || inside(m, x.r1, x.c1))) return;
      this.each(s, x, (r, c, cell) => cell && (r !== x.r1 || c !== x.c1) && this.put(s, r, c, { s: cell.s }));
      this.setMerge(s, x);
    });
  }
  /** Sort the rows of the range on its columns, in order; empty cells stay at the end. */
  sort(s: Sheet, x: Range, by: { c: number; down: boolean }[]) {
    const rows = this.copyCells(s, x).map((cells, i) => ({
      cells,
      i,
      v: by.map((k) => this.value(s, x.r1 + i, k.c)),
    }));
    rows.sort((a, b) => {
      for (let k = 0; k < by.length; k++) {
        const [v, z] = [a.v[k], b.v[k]];
        const [p, q] = [v === null || v instanceof FormulaError, z === null || z instanceof FormulaError];
        const d = p || q ? Number(p) - Number(q) : (by[k].down ? -1 : 1) * compare(v, z);
        if (d) return d;
      }
      return a.i - b.i;
    });
    this.change(() =>
      rows.forEach(({ cells, i }, k) =>
        cells.forEach((cell, j) =>
          this.put(s, x.r1 + k, x.c1 + j, whole(cell?.f ? { ...cell, f: shiftFormula(cell.f, k - i, 0) } : cell)),
        ),
      ),
    );
  }
  /** Drag of the corner of a selection: numbers continue their series, the rest is copied. */
  fill(s: Sheet, from: Range, to: Range) {
    const down = to.r2 > from.r2 || to.r1 < from.r1;
    const cells = this.copyCells(s, from);
    this.change(() => {
      this.grow(s, to.r2 + 1, to.c2 + 1);
      const lines = down ? from.c2 - from.c1 + 1 : from.r2 - from.r1 + 1;
      const n = down ? from.r2 - from.r1 + 1 : from.c2 - from.c1 + 1;
      const start = down ? to.r1 - from.r1 : to.c1 - from.c1;
      const end = down ? to.r2 - from.r1 : to.c2 - from.c1;
      for (let line = 0; line < lines; line++) {
        const src = Array.from({ length: n }, (_, i) => (down ? cells[i][line] : cells[line][i]));
        const nums = src.map((x) => (typeof x?.v === "number" && !x.f ? x.v : null));
        const isDate = src[0]?.s?.fmt?.includes("yy");
        const series = nums.every((v) => v !== null) && (n > 1 || isDate);
        const step = series ? (n > 1 ? (nums[n - 1]! - nums[0]!) / (n - 1) : 1) : 0;
        for (let i = start; i <= end; i++) {
          if (i >= 0 && i < n) continue;
          const k = ((i % n) + n) % n;
          const x = src[k];
          const [r, c] = down ? [from.r1 + i, from.c1 + line] : [from.r1 + line, from.c1 + i];
          if (x?.f) this.put(s, r, c, { ...x, f: shiftFormula(x.f, down ? i - k : 0, down ? 0 : i - k) });
          else if (series) this.put(s, r, c, { ...x, v: Number((nums[0]! + step * i).toPrecision(14)) });
          else this.put(s, r, c, x ?? {});
        }
      }
    });
  }
  resize(s: Sheet, axis: "r" | "c", i: number, size: number) {
    this.change(() => {
      if (axis === "c") s.widths.set(s.cols[i], Math.round(Math.min(800, Math.max(24, size))));
      else s.heights.set(s.rows[i], Math.round(Math.min(600, Math.max(16, size))));
    });
  }
  set(
    s: Sheet,
    name: "freeze" | "filter" | "views" | "color" | "hidden" | "plain" | "pivot" | keyof Rules,
    value: unknown,
  ) {
    if (name === "filter" && s.local !== undefined) {
      return this.setLocal(s, value as Filter | null);
    }
    this.change(() => (value === null ? s.map.delete(name) : s.map.set(name, value)));
  }
  /** Adds or replaces a rule of a sheet. */
  rule<K extends keyof Rules>(s: Sheet, name: K, rule: Rules[K][number]) {
    const list = s.rules[name] as { id: string }[];
    const next = list.some((x) => x.id === rule.id) ? list.map((x) => (x.id === rule.id ? rule : x)) : [...list, rule];
    this.set(s, name, next);
  }
  /** Hides rows or columns, or shows again those of the range and next to it. */
  setHidden(s: Sheet, axis: "r" | "c", from: number, to: number, on: boolean) {
    const ids = axis === "r" ? s.rows : s.cols;
    const zone = new Set(ids.slice(Math.max(0, on ? from : from - 1), on ? to + 1 : to + 2));
    const old = s.hide;
    if (on && zone.size + old[axis].length >= ids.length) return;
    const rest = old[axis].filter((id) => !zone.has(id));
    this.change(() => s.map.set("hide", { ...old, [axis]: on ? [...rest, ...zone] : rest }));
  }
  setChart(s: Sheet, chart: Chart | string) {
    this.change(() => (typeof chart === "string" ? s.charts.delete(chart) : s.charts.set(chart.id, chart)));
  }

  /* ── Sheets ── */
  private freeName(base: string) {
    let name =
      base
        .replace(/[[\]:*?/\\]/g, " ")
        .trim()
        .slice(0, 31) || "Feuille";
    for (let i = 2; this.byName(name); i++) name = `${base.slice(0, 27)} ${i}`;
    return name;
  }
  addSheet(base: string, json?: SheetJson): string {
    const map = buildSheet({ ...(json ?? { rows: 200, cols: 26, cells: {} }), name: this.freeName(base) });
    this.change(() => this.sheets.push([map]));
    return map.get("id") as string;
  }
  duplicate(s: Sheet): string {
    const json = sheetJson(this, s);
    const charts = json.charts?.map((c) => ({ ...c, id: newId() }));
    return this.addSheet(s.name, { ...json, charts });
  }
  rename(s: Sheet, to: string) {
    if (!to.trim() || to.trim() === s.name) return;
    this.change(() => {
      const from = s.name;
      s.map.set("name", "\u0000");
      const name = this.freeName(to);
      this.rewriteAll((f) => renameInFormula(f, from, name));
      s.map.set("name", name);
    });
  }
  removeSheet(s: Sheet) {
    const i = this.sheets.toArray().indexOf(s.map);
    if (i >= 0 && this.list.length > 1) this.change(() => this.sheets.delete(i));
  }
  /** Moves a sheet among the tabs. */
  shift(s: Sheet, by: 1 | -1) {
    const list = [...this.list];
    const i = list.indexOf(s);
    if (i < 0 || !list[i + by]) return;
    [list[i], list[i + by]] = [list[i + by], list[i]];
    this.change(() => list.forEach((x, k) => x.map.set("rank", k)));
  }
}

/** A cell that replaces another one completely, note included. */
const whole = (cell: CellData | null | undefined): CellData => ({ n: undefined, ...cell });

export function chartOf(type: Chart["type"], title: string, range: Range, x: number, y: number): Chart {
  return { id: newId(), type, title, range: rangeName(range), x, y, w: 420, h: 260 };
}

function sheetJson(book: Workbook, s: Sheet): SheetJson {
  const cells: [number, number, CellData][] = [];
  s.cells.forEach((cell, k) => {
    const p = s.place(...(k.split(":") as [string, string]));
    if (p) cells.push([p.r, p.c, cell]);
  });
  // From top to bottom: a column that adds the cell above never calls itself too deep.
  cells.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const out: Record<string, CellData> = {};
  for (const [r, c, cell] of cells) {
    if (!cell.f) out[a1(r, c)] = cell;
    else {
      const v = book.value(s, r, c);
      out[a1(r, c)] = { ...cell, v: v instanceof FormulaError ? v.code : v };
    }
  }
  const named = (m: Y.Map<number>, ids: string[], name: (i: number) => string) =>
    Object.fromEntries(ids.flatMap((id, i) => (m.has(id) ? [[name(i), m.get(id)!]] : [])));
  const f = s.filter;
  return {
    name: s.name,
    rows: s.rows.length,
    cols: s.cols.length,
    cells: out,
    widths: named(s.widths, s.cols, colName),
    heights: named(s.heights, s.rows, (i) => String(i + 1)),
    merges: s.mergeList().map(rangeName),
    freeze: s.freeze,
    filter:
      f && s.rows.includes(f.row)
        ? {
            row: s.rows.indexOf(f.row) + 1,
            hidden: Object.fromEntries(
              Object.entries(f.hidden)
                .filter(([c]) => s.cols.includes(c))
                .map(([c, v]) => [colName(s.cols.indexOf(c)), v]),
            ),
          }
        : null,
    charts: [...s.charts.values()],
    ...Object.fromEntries(RULES.flatMap((k) => (s.rules[k].length ? [[k, s.rules[k]]] : []))),
    ...(s.hide.r.length || s.hide.c.length
      ? {
          hide: {
            rows: s.rows.flatMap((id, i) => (s.hide.r.includes(id) ? [i + 1] : [])),
            cols: s.cols.flatMap((id, i) => (s.hide.c.includes(id) ? [colName(i)] : [])),
          },
        }
      : {}),
    ...(s.color ? { color: s.color } : {}),
    ...(s.hidden ? { hidden: true } : {}),
    ...(s.plain ? { plain: true } : {}),
    ...(s.pivot ? { pivot: s.pivot } : {}),
  };
}

export const sheetCodec: Codec = {
  build(doc, content) {
    const sheets = (content as BookJson | null)?.sheets;
    const list = sheets?.length ? sheets : [{ name: "Feuille 1", rows: 200, cols: 26, cells: {} }];
    doc.getArray("sheets").push(list.map(buildSheet));
    const names = doc.getMap<string>("names");
    for (const [k, v] of Object.entries((content as BookJson | null)?.names ?? {})) names.set(k, v);
  },
  read(doc) {
    const book = new Workbook(doc);
    return {
      sheets: book.all().map((s) => sheetJson(book, s)),
      ...(book.names.size ? { names: Object.fromEntries(book.names) } : {}),
    } satisfies BookJson;
  },
};
