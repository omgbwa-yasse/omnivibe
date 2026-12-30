"use client";

import {
  AlignCenter,
  AlignVerticalJustifyCenter,
  AlignLeft,
  AlignRight,
  ArrowDownAZ,
  ArrowUpAZ,
  Baseline,
  Bold,
  ChartColumn,
  ChevronDown,
  Eraser,
  ExternalLink,
  Grid2x2,
  Italic,
  Link2,
  ListFilter,
  MessageSquareText,
  PaintBucket,
  Paintbrush,
  Plus,
  Redo2,
  RotateCw,
  Search,
  Sigma,
  Snowflake,
  Strikethrough,
  TableCellsMerge,
  TableProperties,
  Trash2,
  Underline,
  Undo2,
  WrapText,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { useT } from "@/i18n/client";

import { colorOf, type Live } from "../live";
import { printHtml } from "../print";
import { fill } from "../text";
import { Colors, FONTS, Menu, MenuItem, Sep, Tool, Toolbar } from "../toolbar";
import type { Comment, EditorHandle } from "../types";
import { a1, colName, inside, norm, parseRange, rangeName, refsOf, type Range } from "./address";
import { editText } from "./edit-text";
import { formatValue, nowSerial } from "./format";
import { FormulaError, FRENCH, FUNCTIONS, toCanonical, type Value } from "./formula";
import { SheetDialogs, writePivot, type SheetAsk } from "./dialogs";
import { cellCss, Grid, type Cell, type Outline } from "./grid";
import { SheetMenus } from "./menus";
import { chartOf, Workbook, type CellData, type Sheet, type Style } from "./model";
import { moreWords } from "./more-words";
import { at as ruleAt, choicesOf, look, valid } from "./rules";
import { linkOf, pivotTable, trimSpaces } from "./tools";
import {
  bookText,
  decimals,
  FORMATS,
  hasHeader,
  parseTable,
  parseTsv,
  quoteTsv,
  shown,
  tableAround,
  visibleRows,
} from "./view";
import { sheetWords, type Words } from "./words";

type Place = { r: string; c: string };
type Sel = { sheet: string; a: Place; b: Place };
type Edit = { at: Place; sheet: string; text: string; quick: boolean; ref: [number, number] | null; from: string };
type Anchor = { s: string; r: string; c: string };

const REFS = ["#7c3aed", "#0f766e", "#c2410c", "#be185d", "#15803d"];
const LOCAL = Object.fromEntries(Object.entries(FRENCH).map(([fr, en]) => [en, fr]));
/** Cells copied here, recognised at the next paste by their text. */
let clip: {
  text: string;
  r: number;
  c: number;
  cells: (CellData | null)[][];
  values: Value[][];
  cut: boolean;
} | null = null;

export function SheetEditor({
  live,
  canEdit,
  comments,
  onHandle,
  onOpenComment,
}: {
  live: Live;
  canEdit: boolean;
  comments: Comment[];
  onHandle: (h: EditorHandle & { print(): void }) => void;
  onOpenComment: (id: number) => void;
}) {
  const { locale } = useT();
  const w = sheetWords(locale);
  const x9 = moreWords(locale);
  const [book] = useState(() => new Workbook(live.doc));
  useEffect(() => book.attach(), [book]);
  const version = useSyncExternalStore(
    book.subscribe,
    () => book.version,
    () => 0,
  );
  const [picked, setPicked] = useState<Record<string, Sel>>({});
  const [current, setCurrent] = useState("");
  const [edit, setEdit] = useState<Edit | null>(null);
  const [menu, setMenu] = useState<{ left: number; top: number } | null>(null);
  const [filter, setFilter] = useState<{ c: number; left: number; top: number } | null>(null);
  const [finding, setFinding] = useState(false);
  const [ask, setAsk] = useState<SheetAsk | null>(null);
  const [say, setSay] = useState("");
  const [zoom, setZoom] = useState(100);
  const [formulas, setFormulas] = useState(false);
  const [brush, setBrush] = useState<Style | null>(null);
  const [choose, setChoose] = useState<{ at: Cell; left: number; top: number } | null>(null);
  const plain = useRef(false);
  useEffect(() => {
    if (!say) return;
    const timer = setTimeout(() => setSay(""), 6000);
    return () => clearTimeout(timer);
  }, [say]);
  useEffect(() => {
    book.onRefused = () => setSay(x9.refused);
    return () => void (book.onRefused = null);
  }, [book, x9.refused]);
  const input = useRef<HTMLTextAreaElement>(null);
  const bar = useRef<HTMLInputElement>(null);

  const sheets = book.all();
  const sheet = book.byId(current) ?? sheets.find((s) => !s.hidden) ?? sheets[0];
  const sel = picked[sheet.id];
  const a = (sel && sheet.place(sel.a.r, sel.a.c)) ?? { r: 0, c: 0 };
  const b = (sel && sheet.place(sel.b.r, sel.b.c)) ?? a;
  const range = norm(a, b);
  const { r, c } = a;
  const single = range.r1 === range.r2 && range.c1 === range.c2;
  const cell = sheet.cell(r, c);
  const style = cell?.s ?? {};
  const visible = useMemo(() => {
    void version;
    return visibleRows(book, sheet, locale);
  }, [book, sheet, version, locale]);

  const idsOf = (x: Cell, s = sheet): Place => ({ r: s.rows[x.r], c: s.cols[x.c] });
  function select(p: Cell, q: Cell = p, s: Sheet = sheet) {
    const clamp = (x: Cell) => ({
      r: Math.max(0, Math.min(s.rows.length - 1, x.r)),
      c: Math.max(0, Math.min(s.cols.length - 1, x.c)),
    });
    const [from, to] = [clamp(p), clamp(q)];
    // A selection never cuts a merged cell.
    const x = norm(from, to);
    for (let again = true; again;) {
      again = false;
      for (const m of s.mergeList())
        if (
          m.r1 <= x.r2 &&
          m.r2 >= x.r1 &&
          m.c1 <= x.c2 &&
          m.c2 >= x.c1 &&
          (m.r1 < x.r1 || m.r2 > x.r2 || m.c1 < x.c1 || m.c2 > x.c2)
        ) {
          Object.assign(x, {
            r1: Math.min(m.r1, x.r1),
            r2: Math.max(m.r2, x.r2),
            c1: Math.min(m.c1, x.c1),
            c2: Math.max(m.c2, x.c2),
          });
          again = true;
        }
    }
    const up = to.r < from.r;
    const back = to.c < from.c;
    const start = { r: up ? x.r2 : x.r1, c: back ? x.c2 : x.c1 };
    const end = { r: up ? x.r1 : x.r2, c: back ? x.c1 : x.c2 };
    setPicked((o) => ({ ...o, [s.id]: { sheet: s.id, a: idsOf(start, s), b: idsOf(end, s) } }));
    setCurrent(s.id);
  }

  /* ── Editing one cell ── */
  function startEdit(text: string | null) {
    if (!canEdit) return;
    if (book.lockOf(sheet, r, c)) return setSay(x9.refused);
    const from = editText(cell, locale);
    setEdit({ at: idsOf(a), sheet: sheet.id, text: text ?? from, quick: text !== null, ref: null, from });
  }
  const tabbed = useRef<{ r: number; c: number; from: number } | null>(null);
  function commit(): void {
    if (!edit) return;
    const s = book.byId(edit.sheet);
    const at = s?.place(edit.at.r, edit.at.c);
    setEdit(null);
    if (!s || !at || edit.text === edit.from) return;
    const rule = ruleAt(s.rules.dv, at.r, at.c);
    const before = s.cell(at.r, at.c);
    book.type(s, at.r, at.c, closeParens(edit.text), locale);
    if (rule?.strict && !valid(book, s, rule, book.value(s, at.r, at.c))) {
      book.write(s, at.r, at.c, before ?? { n: undefined });
      return setSay(rule.help || x9.invalid);
    }
    fitRow(s, at.r);
  }
  /** A row with wrapped texts grows to show them. */
  function fitRow(s: Sheet, row: number) {
    let lines = 1;
    let size = 10;
    s.cols.forEach((_, i) => {
      const x = s.cell(row, i);
      if (!x?.s?.wrap) return;
      size = Math.max(size, x.s.size ?? 10);
      const text = shown(book, s, row, i, locale);
      const n = text
        .split("\n")
        .reduce((k, l) => k + Math.max(1, Math.ceil(measure(l, x.s) / Math.max(20, s.width(i) - 10))), 0);
      lines = Math.max(lines, n);
    });
    const h = Math.max(24, Math.ceil(lines * size * 1.8) + 5);
    if (lines > 1 && h > s.height(row)) book.resize(s, "r", row, h);
  }
  const pointing = edit?.text.startsWith("=") ?? false;
  function point(x: Range, more: boolean): boolean {
    if (!edit || !pointing) {
      if (edit) commit();
      return false;
    }
    const el = document.activeElement === bar.current ? bar.current! : input.current!;
    const caret = el.selectionStart ?? edit.text.length;
    const old = edit.ref && (more || caret === edit.ref[1]) ? edit.ref : null;
    if (!old && !/[=(;,:+\-*/^&<>]\s*$/.test(edit.text.slice(0, caret))) {
      if (!more) commit();
      return false;
    }
    const own = edit.sheet === sheet.id;
    const name = `${own ? "" : /^[\p{L}_][\p{L}\p{N}_]*$/u.test(sheet.name) ? `${sheet.name}!` : `'${sheet.name.replace(/'/g, "''")}'!`}${rangeName(x)}`;
    const [i, j] = old ?? [caret, el.selectionEnd ?? caret];
    const text = edit.text.slice(0, i) + name + edit.text.slice(j);
    setEdit({ ...edit, text, ref: [i, i + name.length] });
    requestAnimationFrame(() => el.setSelectionRange(i + name.length, i + name.length));
    return true;
  }

  /* ── Moves ── */
  const step = (from: number, by: number, axis: "r" | "c"): number => {
    if (axis === "c") {
      const cols = sheet.colOff.size
        ? sheet.cols.flatMap((_, i) => (sheet.colOff.has(i) ? [] : [i]))
        : sheet.cols.map((_, i) => i);
      const k = Math.max(0, cols.indexOf(from));
      return cols[Math.max(0, Math.min(cols.length - 1, k + by))];
    }
    const k = visible.indexOf(from);
    return visible[Math.max(0, Math.min(visible.length - 1, (k < 0 ? 0 : k) + by))];
  };
  /** Next edge of the filled cells, as with Ctrl and an arrow in every spreadsheet. */
  function edge(from: Cell, by: 1 | -1, axis: "r" | "c"): Cell {
    const has = (x: Cell) => {
      const v = book.value(sheet, x.r, x.c);
      return v !== null && v !== "";
    };
    const next = (x: Cell) => ({ ...x, [axis]: step(x[axis], by, axis) });
    let x = next(from);
    const run = has(from) && has(x);
    for (;;) {
      const y = next(x);
      if (y[axis] === x[axis] || (run ? !has(y) : has(x))) return x;
      x = y;
    }
  }
  function go(by: number, axis: "r" | "c", e: { shiftKey: boolean; ctrl?: boolean }) {
    const from = e.shiftKey ? b : a;
    const m = !e.shiftKey && sheet.mergeList().find((q) => inside(q, a.r, a.c));
    const start = m && by > 0 ? { ...from, [axis]: axis === "r" ? m.r2 : m.c2 } : from;
    const to = e.ctrl ? edge(start, by > 0 ? 1 : -1, axis) : { ...start, [axis]: step(start[axis], by, axis) };
    select(e.shiftKey ? a : to, to);
  }
  /** After Enter or Tab: next cell, inside the selection when there is one. */
  function advance(by: 1 | -1, axis: "r" | "c") {
    if (single || sheet.mergeList().some((m) => rangeName(m) === rangeName(range))) {
      // A row typed with Tab: Enter comes back under its first cell.
      const from = tabbed.current?.r === a.r && tabbed.current.c === a.c ? tabbed.current.from : a.c;
      tabbed.current = null;
      if (axis === "r" && by > 0 && from !== a.c) {
        const to = { r: step(a.r, 1, "r"), c: from };
        return select(to, to);
      }
      if (axis === "c") tabbed.current = { r: a.r, c: step(a.c, by, "c"), from };
      return go(by, axis, { shiftKey: false });
    }
    const [h, wide] = [range.r2 - range.r1 + 1, range.c2 - range.c1 + 1];
    const i = axis === "r" ? (c - range.c1) * h + (r - range.r1) : (r - range.r1) * wide + (c - range.c1);
    const n = (i + by + h * wide) % (h * wide);
    const at =
      axis === "r"
        ? { r: range.r1 + (n % h), c: range.c1 + Math.floor(n / h) }
        : { r: range.r1 + Math.floor(n / wide), c: range.c1 + (n % wide) };
    // The active cell moves; the selection is kept as its opposite corner allows.
    select(at);
  }

  function key(e: React.KeyboardEvent<HTMLTextAreaElement | HTMLInputElement>) {
    if (e.nativeEvent.isComposing) return;
    const ctrl = e.ctrlKey || e.metaKey;
    const k = e.key;
    const arrows: Record<string, [1 | -1, "r" | "c"]> = {
      ArrowDown: [1, "r"],
      ArrowUp: [-1, "r"],
      ArrowRight: [1, "c"],
      ArrowLeft: [-1, "c"],
    };
    const inCell = e.currentTarget === input.current;
    if (edit) {
      if (k === "Escape") setEdit(null);
      else if (k === "Enter" && (e.altKey || ctrl) && inCell) {
        const el = e.currentTarget;
        const i = el.selectionStart ?? edit.text.length;
        setEdit({ ...edit, text: `${edit.text.slice(0, i)}\n${edit.text.slice(el.selectionEnd ?? i)}`, ref: null });
        requestAnimationFrame(() => el.setSelectionRange(i + 1, i + 1));
      } else if (k === "Enter" || k === "Tab") {
        if (k === "Tab" && suggestions.length) complete(suggestions[0]);
        else {
          const home = edit.sheet !== sheet.id ? book.byId(edit.sheet) : undefined;
          commit();
          if (home) setCurrent(home.id);
          else advance(e.shiftKey ? -1 : 1, k === "Enter" ? "r" : "c");
          input.current?.focus({ preventScroll: true });
        }
      } else if (arrows[k] && edit.quick && inCell && !pointing) {
        commit();
        go(...arrows[k], { shiftKey: false });
      } else return;
      e.preventDefault();
      return;
    }
    if (!inCell) return;
    const low = k.toLowerCase();
    if (arrows[k]) go(...arrows[k], { shiftKey: e.shiftKey, ctrl });
    else if (k === "Tab") advance(e.shiftKey ? -1 : 1, "c");
    else if (k === "Enter") advance(e.shiftKey ? -1 : 1, "r");
    else if (k === "F2" && e.shiftKey && canEdit) setAsk("note");
    else if (k === "F2") startEdit(null);
    else if (k === " " && canEdit && ruleAt(sheet.rules.dv, r, c)?.kind === "check") toggleCheck();
    else if (ctrl && canEdit && low === "k") setAsk("link");
    else if (ctrl && canEdit && k === ";") book.type(sheet, r, c, dayText(locale), locale);
    else if (ctrl && canEdit && low === "r" && range.c2 > range.c1) book.fill(sheet, { ...range, c2: range.c1 }, range);
    else if (ctrl && e.shiftKey && low === "v") {
      plain.current = true;
      return;
    } else if (k === "PageDown" || k === "PageUp") go(k === "PageDown" ? 20 : -20, "r", e);
    else if (k === "Home" || k === "End") {
      const used = sheet.used();
      const to =
        k === "Home"
          ? { r: ctrl ? 0 : b.r, c: 0 }
          : { r: ctrl ? Math.max(0, used.rows - 1) : b.r, c: Math.max(0, used.cols - 1) };
      select(e.shiftKey ? a : to, to);
    } else if (k === "Delete" || k === "Backspace") {
      if (canEdit) book.clear(sheet, range);
    } else if (ctrl && low === "a") {
      const t = tableAround(book, sheet, r, c);
      const all = rangeName(t) === rangeName(range) || (t.r1 === t.r2 && t.c1 === t.c2);
      if (all) select({ r: 0, c: 0 }, { r: sheet.rows.length - 1, c: sheet.cols.length - 1 });
      else select({ r: t.r1, c: t.c1 }, { r: t.r2, c: t.c2 });
    } else if (ctrl && low === "f") setFinding(true);
    else if (ctrl && canEdit && low === "z") book.undo?.[e.shiftKey ? "redo" : "undo"]();
    else if (ctrl && canEdit && low === "y") book.undo?.redo();
    else if (ctrl && canEdit && low === "b") book.style(sheet, range, { b: !style.b });
    else if (ctrl && canEdit && low === "i") book.style(sheet, range, { i: !style.i });
    else if (ctrl && canEdit && low === "u") book.style(sheet, range, { u: !style.u });
    else if (ctrl && canEdit && low === "d" && range.r2 > range.r1) book.fill(sheet, { ...range, r2: range.r1 }, range);
    else return;
    e.preventDefault();
  }

  function clipboard(e: React.ClipboardEvent, kind: "copy" | "cut" | "paste") {
    e.preventDefault();
    if (kind !== "paste") {
      const used = sheet.used();
      const x = {
        ...range,
        r2: Math.max(range.r1, Math.min(range.r2, used.rows - 1)),
        c2: Math.max(range.c1, Math.min(range.c2, used.cols - 1)),
      };
      const rows = visible.filter((i) => i >= x.r1 && i <= x.r2);
      const text = rows
        .map((i) =>
          Array.from({ length: x.c2 - x.c1 + 1 }, (_, k) => quoteTsv(shown(book, sheet, i, x.c1 + k, locale))).join(
            "\t",
          ),
        )
        .join("\n");
      e.clipboardData.setData("text/plain", text);
      const cells = rows.map((i) => book.copyCells(sheet, { ...x, r1: i, r2: i })[0]);
      const values = rows.map((i) => Array.from({ length: x.c2 - x.c1 + 1 }, (_, k) => book.value(sheet, i, x.c1 + k)));
      clip = { text, r: x.r1, c: x.c1, cells, values, cut: kind === "cut" };
      if (kind === "cut" && canEdit) book.clear(sheet, x);
      return;
    }
    if (!canEdit) return;
    const text = e.clipboardData.getData("text/plain").replace(/\r\n?/g, "\n");
    if (!text) return;
    const bare = plain.current;
    plain.current = false;
    if (bare && clip && clip.text === text.replace(/\n$/, "")) return pasteSpecial("values");
    if (clip && clip.text === text.replace(/\n$/, "") && clip.cells.length) {
      // Cut cells keep the cells their formulas read; copied ones follow their new place.
      book.pasteCells(
        sheet,
        range.r1,
        range.c1,
        clip.cut ? { r: range.r1, c: range.c1, cells: clip.cells } : clip,
        clip.cut ? undefined : range,
      );
      const [h, wide] = [clip.cells.length, clip.cells[0].length];
      if (single) select({ r: range.r1, c: range.c1 }, { r: range.r1 + h - 1, c: range.c1 + wide - 1 });
      clip.cut = false;
      return;
    }
    const block = parseTsv(text);
    book.typeBlock(sheet, range.r1, range.c1, block, locale);
    const s = book.byId(sheet.id)!;
    select(
      { r: range.r1, c: range.c1 },
      { r: range.r1 + block.length - 1, c: range.c1 + Math.max(...block.map((x) => x.length)) - 1 },
      s,
    );
  }

  /* ── Commands ── */
  const toggleCheck = (at: Cell = a) => {
    const x = sheet.cell(at.r, at.c);
    book.write(sheet, at.r, at.c, { ...x, f: undefined, v: book.value(sheet, at.r, at.c) !== true });
  };
  /** Values without their formulas, formatting alone, or rows and columns exchanged. */
  function pasteSpecial(what: "values" | "format" | "transposed") {
    if (!clip) return setSay(x9.pasteNothing);
    const { cells, values } = clip;
    const [h, wide] = [cells.length, cells[0].length];
    const turn = what === "transposed";
    book.change(() => {
      book.addTo(sheet, range.r1 + (turn ? wide : h), range.c1 + (turn ? h : wide));
      cells.forEach((row, i) =>
        row.forEach((x, j) => {
          const [p, q] = turn ? [range.r1 + j, range.c1 + i] : [range.r1 + i, range.c1 + j];
          const v = values[i][j];
          const own = sheet.cell(p, q);
          const value = v instanceof FormulaError ? v.code : v;
          book.write(
            sheet,
            p,
            q,
            what === "format"
              ? { ...own, s: x?.s }
              : { v: value, s: turn ? x?.s : { ...own?.s, fmt: own?.s?.fmt ?? x?.s?.fmt } },
          );
        }),
      );
    });
    select(
      { r: range.r1, c: range.c1 },
      { r: range.r1 + (turn ? wide : h) - 1, c: range.c1 + (turn ? h : wide) - 1 },
      book.byId(sheet.id),
    );
  }
  const visibleSheets = sheets.filter((s) => !s.hidden || s === sheet);
  const table = single ? tableAround(book, sheet, r, c) : range;
  const link = linkOf(book, sheet, r, c);
  const follow = (at: Cell) => {
    const url = linkOf(book, sheet, at.r, at.c);
    if (url) window.open(url, "_blank", "noopener,noreferrer");
    return !!url;
  };
  // The copied look goes on the next cells picked with the mouse.
  const brushRef = useRef<() => void>(() => undefined);
  useEffect(() => {
    brushRef.current = () => {
      if (!brush) return;
      book.change(() => {
        for (let i = range.r1; i <= Math.min(range.r2, sheet.rows.length - 1); i++)
          for (let j = range.c1; j <= range.c2; j++) book.write(sheet, i, j, { ...sheet.cell(i, j), s: brush });
      });
      setBrush(null);
    };
  });
  useEffect(() => {
    if (!brush) return;
    const put = () => setTimeout(() => brushRef.current());
    const stop = (e: KeyboardEvent) => e.key === "Escape" && setBrush(null);
    window.addEventListener("pointerup", put);
    window.addEventListener("keydown", stop);
    return () => {
      window.removeEventListener("pointerup", put);
      window.removeEventListener("keydown", stop);
    };
  }, [brush]);
  const css = (patch: Style) => {
    book.style(sheet, range, patch);
    if (patch.wrap || patch.size) for (let i = range.r1; i <= Math.min(range.r2, range.r1 + 200); i++) fitRow(sheet, i);
  };
  function sort(down: boolean, by = c, x = single ? tableAround(book, sheet, r, c) : range) {
    const head = sheet.filter ? sheet.rows.indexOf(sheet.filter.row) : -1;
    const skip = head >= x.r1 && head < x.r2 ? head - x.r1 + 1 : hasHeader(book, sheet, x) ? 1 : 0;
    book.sort(sheet, { ...x, r1: x.r1 + skip }, [{ c: by, down }]);
  }
  function toggleFilter() {
    if (sheet.filter) return book.set(sheet, "filter", null);
    const t = tableAround(book, sheet, r, c);
    book.set(sheet, "filter", { row: sheet.rows[t.r1], hidden: {} });
  }
  function addChart() {
    const x = single ? tableAround(book, sheet, r, c) : range;
    let left = 46;
    for (let i = 0; i < Math.max(sheet.used().cols, x.c2 + 1); i++) left += sheet.width(i);
    let top = 24;
    for (let i = 0; i < Math.max(x.r1, sheet.freeze.rows); i++) top += sheet.height(i);
    const titled = hasHeader(book, sheet, x) && x.c2 - x.c1 < 2;
    const title = titled ? shown(book, sheet, x.r1, x.c2, locale) : sheet.name;
    book.setChart(sheet, chartOf("bar", title, x, left + 16, top + 8));
  }
  /** Formula on the numbers just above (or to the left), or on the selected ones, written below them. */
  function quickSum(fn: string) {
    let x = range;
    let at: Cell = { r: range.r2 + 1, c: range.c1 };
    if (single) {
      at = a;
      const num = (i: number, j: number) => i >= 0 && j >= 0 && typeof book.value(sheet, i, j) === "number";
      const up = num(r - 1, c);
      let n = 1;
      while (up ? num(r - n - 1, c) : num(r, c - n - 1)) n++;
      if (!up && !num(r, c - 1)) {
        const name = locale === "en" ? fn : (LOCAL[fn] ?? fn);
        setEdit({
          at: idsOf(a),
          sheet: sheet.id,
          text: `=${name}(`,
          quick: false,
          ref: null,
          from: editText(cell, locale),
        });
        input.current?.focus();
        return;
      }
      x = up ? { r1: r - n, r2: r - 1, c1: c, c2: c } : { r1: r, r2: r, c1: c - n, c2: c - 1 };
      book.type(sheet, at.r, at.c, `=${fn}(${rangeName(x)})`, locale);
    } else
      for (let j = x.c1; j <= x.c2; j++)
        book.type(sheet, at.r, j, `=${fn}(${rangeName({ ...x, c1: j, c2: j })})`, locale);
    select(at);
  }
  function fitColumn(i: number) {
    let px = 30;
    sheet.rows.forEach((_, row) => {
      const x = sheet.cell(row, i);
      if (x) px = Math.max(px, measure(shown(book, sheet, row, i, locale), x.s) + 14);
    });
    book.resize(sheet, "c", i, Math.min(500, px));
  }

  /* ── Functions proposed while typing ── */
  const word = edit && pointing ? (/(?:^=|[(;,+\-*/^&<>=])\s*([\p{L}.]{1,})$/u.exec(edit.text)?.[1] ?? "") : "";
  const suggestions = useMemo(() => {
    if (!word) return [];
    const k = word.normalize("NFD").replace(/\p{M}/gu, "").toUpperCase();
    return FUNCTIONS.map((f) => (locale === "en" ? f : (LOCAL[f] ?? f)))
      .filter((f) => f.startsWith(k) && f !== k)
      .sort((x, y) => x.length - y.length)
      .slice(0, 8);
  }, [word, locale]);
  function complete(name: string) {
    if (!edit) return;
    setEdit({
      ...edit,
      text: `${edit.text.slice(0, edit.text.length - word.length)}${name}(`,
      quick: false,
      ref: null,
    });
  }

  /* ── Others on the sheet ── */
  const [peers, setPeers] = useState<{ client: number; name: string; color: string; at: Anchor }[]>([]);
  useEffect(() => {
    const read = () =>
      setPeers(
        [...live.awareness.getStates()].flatMap(([client, s]) => {
          const at = s.sheet as Anchor | undefined;
          const user = s.user as { name?: string; color?: string } | undefined;
          return client === live.doc.clientID || !at
            ? []
            : [{ client, name: user?.name ?? "", color: user?.color ?? colorOf(client), at }];
        }),
      );
    live.awareness.on("change", read);
    read();
    return () => live.awareness.off("change", read);
  }, [live]);
  const mine = idsOf(a);
  useEffect(() => {
    if (live.awareness.getLocalState()?.user)
      book.me = String((live.awareness.getLocalState()?.user as { name?: string })?.name ?? "");
    if (live.awareness.getLocalState()?.user)
      live.awareness.setLocalStateField("sheet", { s: sheet.id, r: mine.r, c: mine.c });
  }, [live, book, sheet.id, mine.r, mine.c]);
  const outlines: Outline[] = peers.flatMap((p) => {
    const at = p.at.s === sheet.id ? sheet.place(p.at.r, p.at.c) : null;
    return at
      ? [
          {
            x: { r1: at.r, r2: at.r, c1: at.c, c2: at.c },
            color: /^#[0-9a-f]{6}$/i.test(p.color) ? p.color : "#5b6678",
            name: p.name,
          },
        ]
      : [];
  });
  if (edit && pointing) {
    const own = book.byId(edit.sheet)?.name;
    refsOf(toCanonical(edit.text)).forEach((q, i) => {
      if (
        (q.sheet ?? own)?.toLowerCase() === sheet.name.toLowerCase() &&
        q.x.r1 < sheet.rows.length &&
        q.x.c1 < sheet.cols.length
      )
        outlines.push({ x: q.x, color: REFS[i % REFS.length], dashed: true });
    });
  }
  const commented = new Map<string, number>();
  for (const m of comments) {
    const at = m.anchor as Anchor | null;
    if (m.parent_id || m.status !== "open" || !at || at.s !== sheet.id) continue;
    const q = sheet.place(at.r, at.c);
    if (q) commented.set(`${q.r}:${q.c}`, m.id);
  }

  /* ── What the panels around use ── */
  const handleRef = useRef({ sheet, range, a });
  useEffect(() => {
    handleRef.current = { sheet, range, a };
  });
  useEffect(() => {
    const move = (s: Sheet, at: Cell) => {
      setPicked((o) => ({
        ...o,
        [s.id]: { sheet: s.id, a: { r: s.rows[at.r], c: s.cols[at.c] }, b: { r: s.rows[at.r], c: s.cols[at.c] } },
      }));
      setCurrent(s.id);
    };
    const find = (anchor: unknown) => {
      const at = anchor as Anchor | null;
      const s = at && book.byId(at.s);
      const q = s && s.place(at.r, at.c);
      return s && q ? { s, q } : null;
    };
    onHandle({
      selection() {
        const { sheet: s, range: x, a: at } = handleRef.current;
        const used = s.used();
        const lines: string[] = [];
        for (let i = x.r1; i <= Math.min(x.r2, used.rows - 1); i++)
          lines.push(
            Array.from({ length: Math.min(x.c2, used.cols - 1) - x.c1 + 1 }, (_, k) =>
              shown(book, s, i, x.c1 + k, locale),
            ).join("\t"),
          );
        const text = lines.join("\n");
        return {
          text: `${book.all().length > 1 ? `${s.name} ` : ""}${rangeName(x)}${text.trim() ? `\n${text}` : ""}`,
          anchor: { s: s.id, r: s.rows[at.r], c: s.cols[at.c] },
        };
      },
      text() {
        const { sheet: s, a: at } = handleRef.current;
        return `${bookText(book, locale)}\n\n[${s.name}!${a1(at.r, at.c)}]`;
      },
      goTo(m) {
        const at = find(m.anchor);
        if (at) move(at.s, at.q);
        return !!at;
      },
      apply: () => false,
      insert(text, mode, from) {
        const at = find(from?.anchor) ?? { s: handleRef.current.sheet, q: handleRef.current.a };
        const block = parseTable(text);
        if (!block.length) return false;
        // The assistant writes the functions in English or in French: both are understood.
        const place = mode === "end" ? { r: at.s.used().rows + (at.s.used().rows ? 1 : 0), c: 0 } : at.q;
        book.typeBlock(at.s, place.r, place.c, block, locale);
        move(at.s, place);
        return true;
      },
      print: () => printSheet(book, handleRef.current.sheet, locale),
    });
  }, [book, locale, onHandle]);

  const barText = edit ? edit.text : editText(cell, locale);
  const numbers = useMemo(() => {
    void version;
    if (single) return null;
    const out: number[] = [];
    const used = sheet.used();
    for (let i = range.r1; i <= Math.min(range.r2, used.rows - 1); i++)
      for (let j = range.c1; j <= Math.min(range.c2, used.cols - 1); j++) {
        const v = book.value(sheet, i, j);
        if (typeof v === "number") out.push(v);
      }
    return out.length
      ? {
          n: out.length,
          sum: out.reduce((p, q) => p + q, 0),
          min: out.reduce((p, q) => Math.min(p, q)),
          max: out.reduce((p, q) => Math.max(p, q)),
        }
      : null;
  }, [book, sheet, version, single, range.r1, range.r2, range.c1, range.c2]);

  const rowCount = range.r2 - range.r1 + 1;
  const colCount = range.c2 - range.c1 + 1;
  const cellItems = (close: () => void) => {
    const run = (fn: () => void) => () => (close(), fn());
    const near = (set: Set<number>, from: number, to: number) => {
      for (let i = from - 1; i <= to + 1; i++) if (set.has(i)) return true;
      return false;
    };
    const group = (axis: "r" | "c") => {
      const z = axis === "r" ? { ...range, c1: 0, c2: 0 } : { ...range, r1: 0, r2: 0 };
      book.rule(sheet, "groups", { id: Math.random().toString(36).slice(2, 9), axis, range: rangeName(z) });
    };
    const groups = sheet.rules.groups.filter((g) => {
      const z = parseRange(g.range);
      return z && (g.axis === "r" ? z.r1 <= range.r2 && z.r2 >= range.r1 : z.c1 <= range.c2 && z.c2 >= range.c1);
    });
    const frozen = sheet.freeze.rows + sheet.freeze.cols > 0;
    return (
      <>
        <MenuItem onClick={run(() => book.move(sheet, "r", range.r1, rowCount))}>{w.rowAbove}</MenuItem>
        <MenuItem onClick={run(() => book.move(sheet, "r", range.r2 + 1, rowCount))}>{w.rowBelow}</MenuItem>
        <MenuItem onClick={run(() => book.move(sheet, "c", range.c1, colCount))}>{w.colBefore}</MenuItem>
        <MenuItem onClick={run(() => book.move(sheet, "c", range.c2 + 1, colCount))}>{w.colAfter}</MenuItem>
        <span className="my-1 border-t border-line" />
        <MenuItem icon={ArrowDownAZ} onClick={run(() => sort(false))}>
          {w.sortUp}
        </MenuItem>
        <MenuItem icon={ArrowUpAZ} onClick={run(() => sort(true))}>
          {w.sortDown}
        </MenuItem>
        <MenuItem
          icon={Snowflake}
          onClick={run(() =>
            book.set(
              sheet,
              "freeze",
              frozen ? { rows: 0, cols: 0 } : r || c ? { rows: r, cols: c } : { rows: 1, cols: 0 },
            ),
          )}
        >
          {frozen ? w.unfreeze : w.freeze}
        </MenuItem>
        <span className="my-1 border-t border-line" />
        <MenuItem onClick={run(() => book.setHidden(sheet, "r", range.r1, range.r2, true))}>{x9.hideRows}</MenuItem>
        <MenuItem onClick={run(() => book.setHidden(sheet, "c", range.c1, range.c2, true))}>{x9.hideCols}</MenuItem>
        {near(sheet.rowOff, range.r1, range.r2) && (
          <MenuItem onClick={run(() => book.setHidden(sheet, "r", range.r1, range.r2, false))}>{x9.showRows}</MenuItem>
        )}
        {near(sheet.colOff, range.c1, range.c2) && (
          <MenuItem onClick={run(() => book.setHidden(sheet, "c", range.c1, range.c2, false))}>{x9.showCols}</MenuItem>
        )}
        <MenuItem onClick={run(() => group("r"))}>{x9.groupRows}</MenuItem>
        <MenuItem onClick={run(() => group("c"))}>{x9.groupCols}</MenuItem>
        {groups.length > 0 && (
          <MenuItem
            onClick={run(() =>
              book.set(
                sheet,
                "groups",
                sheet.rules.groups.filter((g) => !groups.includes(g)),
              ),
            )}
          >
            {x9.ungroup}
          </MenuItem>
        )}
        <span className="my-1 border-t border-line" />
        <MenuItem icon={MessageSquareText} onClick={run(() => setAsk("note"))}>
          {x9.note}
        </MenuItem>
        <MenuItem icon={Link2} onClick={run(() => setAsk("link"))}>
          {x9.link}
        </MenuItem>
        <span className="my-1 border-t border-line" />
        <MenuItem icon={Eraser} onClick={run(() => book.clear(sheet, range))}>
          {w.clear}
        </MenuItem>
        <MenuItem
          icon={Trash2}
          danger
          disabled={rowCount >= sheet.rows.length}
          onClick={run(() => book.move(sheet, "r", range.r1, -rowCount))}
        >
          {w.delRows}
        </MenuItem>
        <MenuItem
          icon={Trash2}
          danger
          disabled={colCount >= sheet.cols.length}
          onClick={run(() => book.move(sheet, "c", range.c1, -colCount))}
        >
          {w.delCols}
        </MenuItem>
      </>
    );
  };
  const formats: [keyof typeof FORMATS, string][] = [
    ["general", w.general],
    ["number", w.number],
    ["integer", w.integer],
    ["percent", w.percent],
    ["fcfa", "FCFA"],
    ["euro", "Euro (€)"],
    ["dollar", "Dollar ($)"],
    ["date", w.date],
    ["longDate", w.longDate],
    ["dateTime", w.dateTime],
    ["time", w.time],
    ["asText", w.asText],
  ];

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col">
      <SheetMenus
        book={book}
        sheet={sheet}
        range={range}
        table={table}
        canEdit={canEdit}
        x={x9}
        w={w}
        view={{ zoom, formulas }}
        setView={(v) => (v.zoom && setZoom(v.zoom), v.formulas !== undefined && setFormulas(v.formulas))}
        onAsk={setAsk}
        onChart={addChart}
        onSort={sort}
        onFilter={toggleFilter}
        onPaste={pasteSpecial}
        onStamp={(what) => book.type(sheet, r, c, what === "today" ? dayText(locale) : stampText(locale), locale)}
        onCheck={() =>
          book.rule(sheet, "dv", { id: Math.random().toString(36).slice(2, 9), range: rangeName(range), kind: "check" })
        }
        onTrim={() => setSay(fill(x9.trimDone, { n: trimSpaces(book, sheet, table) }))}
        onRefresh={() => {
          const out = sheet.pivot && pivotTable(book, sheet.pivot, locale, x9.total);
          if (out) writePivot(book, sheet, sheet.pivot!, out);
          else setSay(x9.pivotGone);
        }}
        onFit={() => {
          for (let i = range.c1; i <= Math.min(range.c2, range.c1 + 100); i++) fitColumn(i);
        }}
        onShowSheet={(s) => (book.set(s, "hidden", null), setCurrent(s.id))}
      />
      {canEdit && (
        <Toolbar label={w.tools}>
          <Tool icon={Undo2} label={w.undo} onClick={() => book.undo?.undo()} />
          <Tool icon={Redo2} label={w.redo} onClick={() => book.undo?.redo()} />
          <Tool
            icon={Paintbrush}
            label={x9.paint}
            active={!!brush}
            onClick={() => setBrush(brush ? null : { ...cell?.s })}
          />
          <Sep />
          <Tool label={w.percent} active={style.fmt === "0%"} onClick={() => css({ fmt: "0%" })}>
            %
          </Tool>
          <Menu label={w.format} text={formats.find(([k]) => FORMATS[k] === style.fmt)?.[1] ?? "123"}>
            {(close) => [
              ...formats.map(([k, label]) => (
                <MenuItem key={k} active={FORMATS[k] === style.fmt} onClick={() => (close(), css({ fmt: FORMATS[k] }))}>
                  <span className="flex justify-between gap-3">
                    {label}
                    <span className="text-muted">
                      {k !== "general" &&
                        k !== "asText" &&
                        formatValue(
                          /date|time/i.test(k) ? 46385.6 : k === "percent" ? 0.15 : 1234.5,
                          FORMATS[k],
                          locale,
                        )}
                    </span>
                  </span>
                </MenuItem>
              )),
              <MenuItem key="custom" onClick={() => (close(), setAsk("format"))}>
                {x9.customFormat}
              </MenuItem>,
            ]}
          </Menu>
          <Tool label={w.less} onClick={() => css({ fmt: decimals(style.fmt, -1) })}>
            ,0
          </Tool>
          <Tool label={w.more} onClick={() => css({ fmt: decimals(style.fmt, 1) })}>
            ,00
          </Tool>
          <Sep />
          <Tool icon={Bold} label={w.bold} active={!!style.b} onClick={() => css({ b: !style.b })} />
          <Tool icon={Italic} label={w.italic} active={!!style.i} onClick={() => css({ i: !style.i })} />
          <Tool icon={Underline} label={w.underline} active={!!style.u} onClick={() => css({ u: !style.u })} />
          <Tool icon={Strikethrough} label={w.strike} active={!!style.s} onClick={() => css({ s: !style.s })} />
          <Menu
            label={x9.font}
            text={<span className="max-w-20 truncate">{style.font?.split(",")[0].replace(/"/g, "") ?? x9.font}</span>}
          >
            {(close) => [
              <MenuItem key="none" active={!style.font} onClick={() => (close(), css({ font: undefined }))}>
                {w.general}
              </MenuItem>,
              ...FONTS.map((f) => (
                <MenuItem key={f} active={style.font === f} onClick={() => (close(), css({ font: f }))}>
                  <span style={{ fontFamily: f }}>{f.split(",")[0].replace(/"/g, "")}</span>
                </MenuItem>
              )),
            ]}
          </Menu>
          <Menu label={w.size} text={style.size ?? 10}>
            {(close) =>
              [8, 9, 10, 11, 12, 14, 18, 24, 36].map((n) => (
                <MenuItem
                  key={n}
                  active={(style.size ?? 10) === n}
                  onClick={() => (close(), css({ size: n === 10 ? undefined : n }))}
                >
                  {n}
                </MenuItem>
              ))
            }
          </Menu>
          <Menu icon={Baseline} label={w.color}>
            {(close) => (
              <Colors value={style.color} none={w.none} onPick={(v) => (close(), css({ color: v ?? undefined }))} />
            )}
          </Menu>
          <Menu icon={PaintBucket} label={w.background}>
            {(close) => (
              <Colors value={style.bg} none={w.none} onPick={(v) => (close(), css({ bg: v ?? undefined }))} />
            )}
          </Menu>
          <Menu icon={Grid2x2} label={x9.borders}>
            {(close) => {
              const line = { bc: style.bc, bs: style.bs };
              return (
                <>
                  {(
                    [
                      ["all", x9.bAll],
                      ["outer", x9.bOuter],
                      ["top", x9.bTop],
                      ["bottom", x9.bBottom],
                      ["none", x9.bNone],
                    ] as const
                  ).map(([k, label]) => (
                    <MenuItem key={k} onClick={() => (close(), book.border(sheet, range, k, line))}>
                      {label}
                    </MenuItem>
                  ))}
                  <span className="my-1 border-t border-line" />
                  <MenuItem
                    active={style.bs === "thick"}
                    disabled={!style.border}
                    onClick={() => (close(), css({ bs: style.bs === "thick" ? undefined : "thick" }))}
                  >
                    {x9.bThick}
                  </MenuItem>
                  <MenuItem
                    active={style.bs === "dash"}
                    disabled={!style.border}
                    onClick={() => (close(), css({ bs: style.bs === "dash" ? undefined : "dash" }))}
                  >
                    {x9.bDash}
                  </MenuItem>
                  {style.border && (
                    <>
                      <p className="px-2 pt-2 text-xs text-muted">{x9.bColor}</p>
                      <Colors value={style.bc} none={w.none} onPick={(v) => (close(), css({ bc: v ?? undefined }))} />
                    </>
                  )}
                </>
              );
            }}
          </Menu>
          <Sep />
          <Tool
            icon={AlignLeft}
            label={w.left}
            active={style.align === "left"}
            onClick={() => css({ align: style.align === "left" ? undefined : "left" })}
          />
          <Tool
            icon={AlignCenter}
            label={w.center}
            active={style.align === "center"}
            onClick={() => css({ align: style.align === "center" ? undefined : "center" })}
          />
          <Tool
            icon={AlignRight}
            label={w.right}
            active={style.align === "right"}
            onClick={() => css({ align: style.align === "right" ? undefined : "right" })}
          />
          <Menu icon={AlignVerticalJustifyCenter} label={x9.valign}>
            {(close) =>
              (
                [
                  ["top", x9.topA],
                  ["middle", x9.middleA],
                  ["bottom", x9.bottomA],
                ] as const
              ).map(([k, label]) => (
                <MenuItem key={k} active={style.va === k} onClick={() => (close(), css({ va: k }))}>
                  {label}
                </MenuItem>
              ))
            }
          </Menu>
          <Menu icon={RotateCw} label={x9.rotate}>
            {(close) =>
              (
                [
                  [0, x9.noRotate],
                  [45, x9.up45],
                  [-45, x9.down45],
                  [90, x9.up90],
                  [-90, x9.down90],
                ] as const
              ).map(([k, label]) => (
                <MenuItem
                  key={k}
                  active={(style.rot ?? 0) === k}
                  onClick={() => {
                    close();
                    css({ rot: k || undefined });
                    if (k && sheet.height(range.r1) < 60) book.resize(sheet, "r", range.r1, 80);
                  }}
                >
                  {label}
                </MenuItem>
              ))
            }
          </Menu>
          <Tool icon={WrapText} label={w.wrap} active={!!style.wrap} onClick={() => css({ wrap: !style.wrap })} />
          <Tool
            icon={TableCellsMerge}
            label={w.merge}
            disabled={single}
            onClick={() => (book.toggleMerge(sheet, range), select({ r: range.r1, c: range.c1 }))}
          />
          <Tool icon={Eraser} label={w.clearStyle} onClick={() => book.style(sheet, range, null)} />
          <Sep />
          <Menu icon={Sigma} label={w.functions}>
            {(close) => [
              ...(
                [
                  ["SUM", w.sum],
                  ["AVERAGE", w.average],
                  ["COUNT", w.count],
                  ["MIN", w.min],
                  ["MAX", w.max],
                ] as const
              ).map(([fn, label]) => (
                <MenuItem key={fn} onClick={() => (close(), quickSum(fn))}>
                  {label}
                </MenuItem>
              )),
              <MenuItem key="all" onClick={() => (close(), setAsk("functions"))}>
                {x9.allFunctions}…
              </MenuItem>,
            ]}
          </Menu>
          <Tool icon={ListFilter} label={w.filter} active={!!sheet.filter} onClick={toggleFilter} />
          <Tool icon={ChartColumn} label={w.chart} onClick={addChart} />
          <Tool icon={Link2} label={x9.link} onClick={() => setAsk("link")} />
          <Tool icon={MessageSquareText} label={x9.note} active={!!cell?.n} onClick={() => setAsk("note")} />
          <Menu icon={TableProperties} label={w.cells}>
            {cellItems}
          </Menu>
          <Tool icon={Search} label={w.find} active={finding} onClick={() => setFinding(!finding)} />
        </Toolbar>
      )}
      <div className="flex items-center gap-2 border-b border-line bg-surface px-2 py-1">
        <input
          key={`${sheet.id}${rangeName(range)}`}
          aria-label={w.address}
          title={w.address}
          defaultValue={rangeName(range)}
          onKeyDown={(e) => {
            if (e.key !== "Enter") return;
            e.preventDefault(); // the key must not reach the cell that takes the focus
            const x = parseRange(e.currentTarget.value);
            if (x) select({ r: x.r1, c: x.c1 }, { r: x.r2, c: x.c2 });
            input.current?.focus({ preventScroll: true });
          }}
          className="h-8 w-20 rounded-md border border-line bg-surface px-2 text-center text-sm"
        />
        <span aria-hidden className="text-sm text-muted italic">
          fx
        </span>
        <input
          ref={bar}
          aria-label={w.bar}
          value={barText.replace(/\n/g, " ")}
          readOnly={!canEdit}
          spellCheck={false}
          autoComplete="off"
          onFocus={() => !edit && startEdit(null)}
          onChange={(e) => edit && setEdit({ ...edit, text: e.target.value, ref: null })}
          onKeyDown={key}
          onBlur={(e) => {
            if (e.relatedTarget !== input.current && !pointing) commit();
          }}
          className="h-8 min-w-0 flex-1 rounded-md border border-line bg-surface px-2 text-sm"
        />
        {link && (
          <a
            href={link}
            target="_blank"
            rel="noopener noreferrer"
            title={link}
            className="inline-flex h-8 items-center gap-1 rounded-md px-2 text-sm text-brand hover:underline"
          >
            <ExternalLink className="size-4" aria-hidden />
            {x9.openLink}
          </a>
        )}
      </div>
      {say && (
        <p role="status" className="border-b border-line bg-warning-subtle px-3 py-1.5 text-sm text-warning-text">
          {say}
        </p>
      )}
      {finding && (
        <FindBar
          book={book}
          sheet={sheet}
          locale={locale}
          w={w}
          canEdit={canEdit}
          active={a}
          onGo={select}
          onClose={() => (setFinding(false), input.current?.focus())}
        />
      )}
      <div className="relative flex min-h-0 flex-1">
        <Grid
          book={book}
          sheet={sheet}
          version={version}
          visible={visible}
          range={range}
          active={a}
          edit={edit && edit.sheet === sheet.id ? edit : null}
          outlines={outlines}
          commented={commented}
          canEdit={canEdit}
          locale={locale}
          w={w}
          input={input}
          onSelect={select}
          onPoint={point}
          onEditStart={startEdit}
          onEditText={(text) => edit && setEdit({ ...edit, text, ref: null })}
          onKeyDown={key}
          onClipboard={clipboard}
          onBlur={() => {
            // Leaving for the formula bar, or picking cells for a formula, keeps the edit open.
            requestAnimationFrame(() => {
              if (
                document.activeElement !== bar.current &&
                document.activeElement !== input.current &&
                !pointing &&
                document.hasFocus()
              )
                commit();
            });
          }}
          onFill={(to) => {
            book.fill(sheet, range, to);
            select({ r: to.r1, c: to.c1 }, { r: to.r2, c: to.c2 }, book.byId(sheet.id));
          }}
          onMenu={(left, top) => setMenu({ left, top })}
          onFilter={(i, box) => setFilter({ c: i, left: box.left, top: box.bottom + 4 })}
          onOpenComment={onOpenComment}
          onFit={fitColumn}
          onAddRows={() => book.addRows(sheet, 200)}
          formulas={formulas}
          zoom={zoom / 100}
          onChoose={(at, kind, box) =>
            kind === "check" ? toggleCheck(at) : setChoose({ at, left: box.left, top: box.bottom + 2 })
          }
          onLink={follow}
        />
        {edit && suggestions.length > 0 && (
          <ul
            className="absolute start-30 top-0 z-30 rounded-md border border-line bg-surface p-1 text-sm shadow-lg"
            aria-label={w.functions}
          >
            {suggestions.map((f) => (
              <li key={f}>
                <button
                  type="button"
                  className="w-full rounded px-2 py-1 text-start hover:bg-gray-100 dark:hover:bg-gray-800"
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => complete(f)}
                >
                  {f}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      {menu && (
        <Popup left={menu.left} top={menu.top} onClose={() => setMenu(null)}>
          {cellItems(() => setMenu(null))}
        </Popup>
      )}
      {choose && (
        <Popup left={choose.left} top={choose.top} onClose={() => setChoose(null)}>
          {["", ...choicesOf(book, sheet, ruleAt(sheet.rules.dv, choose.at.r, choose.at.c) ?? CHOICES)].map((v) => (
            <MenuItem
              key={v}
              active={!!v && String(book.value(sheet, choose.at.r, choose.at.c) ?? "") === v}
              onClick={() => {
                book.type(sheet, choose.at.r, choose.at.c, v, locale);
                setChoose(null);
              }}
            >
              {v || w.emptyValue}
            </MenuItem>
          ))}
        </Popup>
      )}
      {ask && (
        <SheetDialogs
          key={ask}
          ask={ask}
          book={book}
          sheet={sheet}
          range={ask === "sort" || ask === "dupes" ? table : range}
          sources={{ table, r, c }}
          locale={locale}
          x={x9}
          onClose={() => setAsk(null)}
          onSay={setSay}
          onWrite={(text) => book.type(sheet, r, c, text, locale)}
          onFunction={(name) => {
            startEdit(`=${name}(`);
            setTimeout(() => input.current?.focus({ preventScroll: true }), 50);
          }}
          onCreated={setCurrent}
        />
      )}
      {filter && (
        <Popup left={filter.left} top={filter.top} onClose={() => setFilter(null)}>
          <FilterMenu
            book={book}
            sheet={sheet}
            c={filter.c}
            locale={locale}
            w={w}
            canEdit={canEdit}
            onSort={(down) => {
              setFilter(null);
              sort(down, filter.c, tableAround(book, sheet, sheet.rows.indexOf(sheet.filter!.row), filter.c));
            }}
          />
        </Popup>
      )}
      <footer className="flex items-center gap-1 overflow-x-auto border-t border-line bg-surface px-2 py-1 text-sm">
        <div role="tablist" aria-label={w.sheets} className="flex items-center gap-1">
          {visibleSheets.map((s) => (
            <span
              key={s.id}
              style={s.color ? { boxShadow: `inset 0 -3px 0 ${s.color}` } : undefined}
              className={`flex items-center rounded-md ${s === sheet ? "bg-brand-subtle font-medium text-brand" : ""}`}
            >
              <button
                type="button"
                role="tab"
                aria-selected={s === sheet}
                onMouseDown={(e) => pointing && e.preventDefault()}
                onClick={() => (pointing || commit(), setCurrent(s.id))}
                className="h-8 max-w-48 truncate px-2.5 pointer-coarse:h-11"
              >
                {s.name}
              </button>
              {s === sheet && canEdit && (
                <Menu icon={ChevronDown} label={w.sheetMenu}>
                  {(close) => (
                    <>
                      <form
                        className="grid gap-1 p-1.5"
                        onSubmit={(e) => {
                          e.preventDefault();
                          book.rename(s, String(new FormData(e.currentTarget).get("name")));
                          close();
                        }}
                      >
                        <label className="grid gap-1 text-xs text-fg">
                          {w.newName}
                          <input name="name" className="input h-8" defaultValue={s.name} maxLength={31} autoFocus />
                        </label>
                        <button className="btn-secondary">{w.rename}</button>
                      </form>
                      <MenuItem onClick={() => (close(), setCurrent(book.duplicate(s)))}>{w.duplicate}</MenuItem>
                      <MenuItem disabled={sheets[0] === s} onClick={() => (close(), book.shift(s, -1))}>
                        {x9.moveLeft}
                      </MenuItem>
                      <MenuItem disabled={sheets.at(-1) === s} onClick={() => (close(), book.shift(s, 1))}>
                        {x9.moveRight}
                      </MenuItem>
                      <MenuItem
                        disabled={sheets.filter((q) => !q.hidden).length < 2}
                        onClick={() => {
                          close();
                          book.set(s, "hidden", true);
                          setCurrent(sheets.find((q) => !q.hidden && q !== s)!.id);
                        }}
                      >
                        {x9.hideSheet}
                      </MenuItem>
                      <p className="px-2 pt-2 text-xs text-muted">{x9.tabColor}</p>
                      <Colors value={s.color} none={w.none} onPick={(v) => (close(), book.set(s, "color", v))} />
                      <MenuItem
                        danger
                        disabled={sheets.length < 2}
                        onClick={() => {
                          close();
                          if (window.confirm(fill(w.removeAsk, { n: s.name }))) book.removeSheet(s);
                        }}
                      >
                        {w.remove}
                      </MenuItem>
                    </>
                  )}
                </Menu>
              )}
            </span>
          ))}
        </div>
        {canEdit && (
          <Tool
            icon={Plus}
            label={w.addSheet}
            onClick={() => setCurrent(book.addSheet(`${w.sheet} ${sheets.length + 1}`))}
          />
        )}
        {numbers && (
          <p className="ms-auto shrink-0 ps-4 text-xs text-muted tabular-nums" role="status">
            {w.sum} {formatValue(numbers.sum, style.fmt ?? "#,##0.##", locale)} · {w.average}{" "}
            {formatValue(numbers.sum / numbers.n, style.fmt ?? "#,##0.##", locale)} · {w.count} {numbers.n} · {w.min}{" "}
            {formatValue(numbers.min, style.fmt ?? "#,##0.##", locale)} · {w.max}{" "}
            {formatValue(numbers.max, style.fmt ?? "#,##0.##", locale)}
          </p>
        )}
      </footer>
    </div>
  );
}

const CHOICES = { id: "", range: "A1", kind: "list" as const, list: [] };
const dayText = (locale: string) => formatValue(Math.floor(nowSerial()), "dd/mm/yyyy", locale);
const stampText = (locale: string) => formatValue(nowSerial(), "dd/mm/yyyy hh:mm", locale);
const closeParens = (t: string) => {
  if (!t.startsWith("=")) return t;
  const bare = t.replace(/"(?:[^"]|"")*"/g, "");
  return t + ")".repeat(Math.max(0, bare.split("(").length - bare.split(")").length));
};

let pen: CanvasRenderingContext2D | null = null;
function measure(text: string, s: Style | undefined): number {
  pen ??= document.createElement("canvas").getContext("2d");
  if (!pen) return text.length * 7;
  pen.font = `${s?.b ? "700 " : ""}${s?.size ? (s.size * 4) / 3 : 13}px ${getComputedStyle(document.body).fontFamily}`;
  return Math.max(...text.split("\n").map((l) => pen!.measureText(l).width));
}

function Popup({
  left,
  top,
  onClose,
  children,
}: {
  left: number;
  top: number;
  onClose: () => void;
  children: React.ReactNode;
}) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const away = (e: PointerEvent) => !box.current?.contains(e.target as Node) && onClose();
    const esc = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", esc);
    };
  }, [onClose]);
  return (
    <div
      ref={box}
      style={{ left: `clamp(8px, ${left}px, calc(100vw - 272px))`, top: `clamp(8px, ${top}px, calc(100dvh - 400px))` }}
      className="fixed z-50 flex max-h-96 w-64 flex-col overflow-y-auto rounded-lg border border-line bg-surface p-1.5 shadow-lg"
    >
      {children}
    </div>
  );
}

function FilterMenu({
  book,
  sheet,
  c,
  locale,
  w,
  canEdit,
  onSort,
}: {
  book: Workbook;
  sheet: Sheet;
  c: number;
  locale: string;
  w: Words;
  canEdit: boolean;
  onSort: (down: boolean) => void;
}) {
  const f = sheet.filter;
  if (!f) return null;
  const id = sheet.cols[c];
  const head = sheet.rows.indexOf(f.row);
  const end = tableAround(book, sheet, head, c).r2;
  const values = [
    ...new Set(Array.from({ length: end - head }, (_, i) => shown(book, sheet, head + 1 + i, c, locale))),
  ].slice(0, 500);
  const hidden = new Set(f.hidden[id] ?? []);
  const save = (next: Set<string>) => book.set(sheet, "filter", { ...f, hidden: { ...f.hidden, [id]: [...next] } });
  return (
    <>
      <p className="px-2 py-1 text-xs font-semibold text-muted">{fill(w.filterOf, { n: colName(c) })}</p>
      {canEdit && (
        <>
          <MenuItem icon={ArrowDownAZ} onClick={() => onSort(false)}>
            {w.sortUp}
          </MenuItem>
          <MenuItem icon={ArrowUpAZ} onClick={() => onSort(true)}>
            {w.sortDown}
          </MenuItem>
          <MenuItem disabled={!hidden.size} onClick={() => save(new Set())}>
            {w.allValues}
          </MenuItem>
        </>
      )}
      <ul className="border-t border-line pt-1">
        {values.map((v) => (
          <li key={v}>
            <label className="flex items-center gap-2 px-2 py-1 text-sm pointer-coarse:py-2.5">
              <input
                type="checkbox"
                disabled={!canEdit}
                checked={!hidden.has(v)}
                onChange={(e) => {
                  const next = new Set(hidden);
                  if (e.target.checked) next.delete(v);
                  else next.add(v);
                  save(next);
                }}
              />
              {v || w.emptyValue}
            </label>
          </li>
        ))}
      </ul>
    </>
  );
}

function FindBar({
  book,
  sheet,
  locale,
  w,
  canEdit,
  active,
  onGo,
  onClose,
}: {
  book: Workbook;
  sheet: Sheet;
  locale: string;
  w: Words;
  canEdit: boolean;
  active: Cell;
  onGo: (at: Cell) => void;
  onClose: () => void;
}) {
  const [q, setQ] = useState("");
  const [by, setBy] = useState("");
  const found = (): Cell[] => {
    if (!q) return [];
    const { rows, cols } = sheet.used();
    const out: Cell[] = [];
    for (let r = 0; r < rows; r++)
      for (let c = 0; c < cols; c++)
        if (shown(book, sheet, r, c, locale).toLowerCase().includes(q.toLowerCase())) out.push({ r, c });
    return out;
  };
  const list = found();
  const next = () => {
    const at = list.find((x) => x.r > active.r || (x.r === active.r && x.c > active.c)) ?? list[0];
    if (at) onGo(at);
  };
  const replaceAll = () =>
    book.change(() => {
      const re = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
      for (const at of list) {
        const x = sheet.cell(at.r, at.c);
        if (x?.f || typeof x?.v === "boolean") continue;
        book.type(
          sheet,
          at.r,
          at.c,
          editText(x, locale).replace(re, () => by),
          locale,
        );
      }
    });
  return (
    <form
      className="flex flex-wrap items-center gap-2 border-b border-line bg-surface px-2 py-1.5"
      onSubmit={(e) => {
        e.preventDefault();
        next();
      }}
      onKeyDown={(e) => e.key === "Escape" && onClose()}
    >
      <input
        autoFocus
        className="input h-8 w-44"
        aria-label={w.findText}
        placeholder={w.findText}
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      <span className="min-w-8 text-sm text-muted tabular-nums" role="status">
        {q && list.length}
      </span>
      <button className="btn-secondary" disabled={!list.length}>
        <ChevronDown className="size-4" aria-hidden />
        {w.findText}
      </button>
      {canEdit && (
        <>
          <input
            className="input h-8 w-44"
            aria-label={w.replaceText}
            placeholder={w.replaceText}
            value={by}
            onChange={(e) => setBy(e.target.value)}
          />
          <button type="button" className="btn-secondary" disabled={!list.length} onClick={replaceAll}>
            {w.replaceAll}
          </button>
        </>
      )}
      <Tool icon={X} label={w.close} onClick={onClose} />
    </form>
  );
}

/** The used part of the sheet, as a plain table. */
function printSheet(book: Workbook, s: Sheet, locale: string) {
  const { rows, cols } = s.used();
  const merges = s.mergeList();
  const table = document.createElement("table");
  table.style.cssText = "border-collapse:collapse;font:10pt Arial,sans-serif;color:#17202e";
  for (const r of visibleRows(book, s, locale).filter((i) => i < rows)) {
    const tr = table.insertRow();
    for (let c = 0; c < cols; c++) {
      if (s.colOff.has(c)) continue;
      const m = merges.find((x) => inside(x, r, c));
      if (m && (m.r1 !== r || m.c1 !== c)) continue;
      const td = tr.insertCell();
      if (m) {
        td.rowSpan = m.r2 - m.r1 + 1;
        td.colSpan = Math.min(m.c2, cols - 1) - m.c1 + 1;
      }
      const v = book.value(s, r, c);
      td.textContent = shown(book, s, r, c, locale);
      Object.assign(td.style, {
        border: "1px solid #b4bdcb",
        padding: "2pt 5pt",
        ...cellCss(look(book, s, r, c), typeof v === "number"),
      });
      td.style.minWidth = `${Math.round(s.width(c) * 0.6)}px`;
    }
  }
  printHtml(table, { size: cols > 7 ? "A4 landscape" : "A4", margin: "12mm" }, "office-sheet-print");
}
