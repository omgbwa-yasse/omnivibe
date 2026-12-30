"use client";

import { ListFilter } from "lucide-react";
import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";

import { a1, colName, inside, norm, type Range } from "./address";
import { ChartBox } from "./chart";
import { FormulaError, toLocal } from "./formula";
import type { CellData, Sheet, Style, Workbook } from "./model";
import { at as ruleAt, dressed, ink, look, valid } from "./rules";
import { linkOf } from "./tools";
import { shown } from "./view";
import type { Words } from "./words";

export type Cell = { r: number; c: number };
export type Outline = { x: Range; color: string; name?: string; dashed?: boolean };
export type GridEdit = { text: string; quick: boolean };

const HW = 46; // width of the row numbers
const HH = 24; // height of the column letters
const LINE = "#e3e8ef";
const BRAND = "#1d4ed8";

type Layout = {
  x: number[]; // left of each column, plus the end
  y: number[]; // top of each row (rows hidden by a filter have no height)
};

function useLayout(sheet: Sheet, version: number, visible: number[]): Layout {
  return useMemo(() => {
    void version;
    const x = [HW];
    for (let c = 0; c < sheet.cols.length; c++) x.push(x[c] + sheet.width(c));
    const y = [HH];
    const on = visible.length === sheet.rows.length ? null : new Set(visible);
    for (let r = 0; r < sheet.rows.length; r++) y.push(y[r] + (!on || on.has(r) ? sheet.height(r) : 0));
    return { x, y };
  }, [sheet, version, visible]);
}

/** Index of the row or column that holds a position. */
function at(list: number[], v: number): number {
  let [lo, hi] = [0, list.length - 2];
  while (lo < hi) {
    const m = (lo + hi + 1) >> 1;
    if (list[m] <= v) lo = m;
    else hi = m - 1;
  }
  return Math.max(0, lo);
}

export function cellCss(s: Style | undefined, numeric: boolean): React.CSSProperties {
  return {
    fontWeight: s?.b ? 700 : undefined,
    fontStyle: s?.i ? "italic" : undefined,
    fontFamily: s?.font,
    textDecoration: [s?.u && "underline", s?.s && "line-through"].filter(Boolean).join(" ") || undefined,
    color: s?.color,
    background: s?.bg,
    fontSize: s?.size ? `${s.size}pt` : undefined,
    textAlign: s?.align ?? (numeric ? "right" : undefined),
    whiteSpace: s?.wrap ? "pre-wrap" : "pre",
    overflowWrap: s?.wrap ? "anywhere" : undefined,
  };
}

const VA = { top: "flex-start", middle: "center", bottom: "flex-end" };
/** Lines of a cell, drawn over the grid. */
function borderCss(s: Style): React.CSSProperties {
  const sides = s.border === true ? "trbl" : String(s.border ?? "");
  const line = `${s.bs === "thick" ? 2 : 1}px ${s.bs === "dash" ? "dashed" : "solid"} ${s.bc ?? "#17202e"}`;
  return {
    borderTop: sides.includes("t") ? line : undefined,
    borderRight: sides.includes("r") ? line : undefined,
    borderBottom: sides.includes("b") ? line : undefined,
    borderLeft: sides.includes("l") ? line : undefined,
  };
}

/** The filled cells of a zone. Drawn again only when the workbook or the shown part changes. */
const Cells = memo(function Cells({
  book,
  sheet,
  version,
  layout,
  r0,
  r1,
  c0,
  c1,
  locale,
  formulas,
}: {
  book: Workbook;
  sheet: Sheet;
  version: number;
  layout: Layout;
  r0: number;
  r1: number;
  c0: number;
  c1: number;
  locale: string;
  formulas: boolean;
}) {
  void version;
  const { x, y } = layout;
  const merges = sheet.mergeList();
  const rules = sheet.rules.cf.length + sheet.rules.bands.length + sheet.rules.dv.length > 0;
  const out: React.ReactNode[] = [];
  const draw = (r: number, c: number, cell: CellData | undefined, box: Range) => {
    const s = look(book, sheet, r, c);
    const v = cell ? book.value(sheet, r, c) : null;
    const text = !cell ? "" : formulas && cell.f ? toLocal(cell.f, locale) : shown(book, sheet, r, c, locale);
    const dv = ruleAt(sheet.rules.dv, r, c);
    const bad = !!dv && !valid(book, sheet, dv, v);
    const link = typeof v === "string" && linkOf(book, sheet, r, c);
    const numeric = typeof v === "number" || typeof v === "boolean" || v instanceof FormulaError;
    const [left, top] = [x[box.c1], y[box.r1]];
    let width = x[box.c2 + 1] - left;
    const height = y[box.r2 + 1] - top;
    const single = box.r1 === box.r2 && box.c1 === box.c2;
    // A long text continues over the empty cells beside it.
    let spill = false;
    if (single && text && !numeric && !s?.wrap && (!s?.align || s.align === "left") && text.length * 6 > width) {
      for (let k = c + 1; k < Math.min(sheet.cols.length, c + 12) && text.length * 8 > width; k++) {
        const next = sheet.cell(r, k);
        if ((next && (next.v !== undefined || next.f || next.s?.bg)) || dv || merges.some((m) => inside(m, r, k)))
          break;
        width += x[k + 1] - x[k];
        spill = true;
      }
    }
    const small =
      numeric &&
      !formulas &&
      !(v instanceof FormulaError) &&
      typeof v !== "boolean" &&
      text.length * 6.4 * ((s?.size ?? 10) / 10) > width - 6;
    if (s?.border)
      out.push(
        <i
          key={`b${r}:${c}`}
          className="pointer-events-none absolute z-1"
          style={{ left: left - 1, top: top - 1, width: width + 1, height: height + 1, ...borderCss(s) }}
        />,
      );
    const side = s?.align ?? (numeric ? "right" : "left");
    out.push(
      <div
        key={`${r}:${c}`}
        title={cell?.n ?? (bad ? dv.help : undefined)}
        className="absolute flex overflow-hidden px-1 leading-[1.35]"
        style={{
          left,
          top,
          width: width - 1,
          height: height - 1,
          alignItems: VA[s?.va ?? (s?.wrap ? "top" : "middle")],
          justifyContent: s?.rot ? { left: "flex-start", center: "center", right: "flex-end" }[side] : undefined,
          paddingInlineEnd: dv?.kind === "list" ? 18 : undefined,
          ...(spill || !single ? { background: "#fff" } : {}),
          ...(s?.bg ? { background: s.bg } : {}),
        }}
      >
        {(cell?.n || bad) && (
          <i
            className="absolute end-0 top-0 size-2 [clip-path:polygon(0_0,100%_0,100%_100%)]"
            style={{ background: bad ? "#d92d20" : "#17202e" }}
          />
        )}
        {dv?.kind === "check" && typeof v !== "string" ? (
          <span
            data-part="check"
            data-at={`${r}:${c}`}
            role="checkbox"
            aria-checked={v === true}
            aria-label={a1(r, c)}
            className={`m-auto flex size-4 cursor-pointer items-center justify-center rounded-sm border-2 text-[11px] leading-none font-bold ${v === true ? "border-[#1d4ed8] bg-[#1d4ed8] text-white" : "border-[#5b6678] bg-white"}`}
          >
            {v === true ? "✓" : ""}
          </span>
        ) : (
          <span
            className={`block overflow-hidden ${s?.rot ? "shrink-0" : "w-full"}`}
            style={{
              ...cellCss(s, numeric),
              background: undefined,
              ...(v instanceof FormulaError ? { color: "#b42318" } : {}),
              ...(typeof v === "boolean" && !s?.align ? { textAlign: "center" } : {}),
              ...(link ? { color: s?.color ?? "#1d4ed8", textDecoration: "underline" } : {}),
              ...(Math.abs(s?.rot ?? 0) === 90
                ? { writingMode: "vertical-rl", rotate: s!.rot === 90 ? "180deg" : undefined }
                : s?.rot
                  ? { rotate: `${-s.rot}deg` }
                  : {}),
              ...(dv?.kind === "list" && text
                ? { borderRadius: 999, paddingInline: 8, width: "auto", background: tint(text), color: ink(tint(text)) }
                : {}),
            }}
          >
            {small ? "#".repeat(Math.max(2, Math.floor((width - 6) / 8))) : text}
          </span>
        )}
        {dv?.kind === "list" && (
          <span
            data-part="list"
            data-at={`${r}:${c}`}
            aria-hidden
            className="absolute end-0 top-1/2 -translate-y-1/2 cursor-pointer px-1 text-[10px] text-[#3f4a5c]"
          >
            ▼
          </span>
        )}
      </div>,
    );
  };
  for (let r = r0; r <= r1; r++) {
    if (y[r + 1] === y[r]) continue;
    for (let c = Math.max(0, c0 - 8); c <= c1; c++) {
      const cell = sheet.cell(r, c);
      if (x[c + 1] === x[c]) continue;
      if ((cell || (rules && dressed(sheet, r, c))) && !merges.some((m) => inside(m, r, c)))
        draw(r, c, cell, { r1: r, r2: r, c1: c, c2: c });
    }
  }
  for (const m of merges)
    if (m.r1 <= r1 && m.r2 >= r0 && m.c1 <= c1 && m.c2 >= c0) draw(m.r1, m.c1, sheet.cell(m.r1, m.c1), m);
  return <>{out}</>;
});

/** The same choice of a list always has the same light colour. */
const TINTS = ["#dbeafe", "#dcf5e3", "#fdeccf", "#fce1ef", "#e6e0fb", "#d3f1ee", "#fde2e2", "#e3e8ef"];
export function tint(text: string): string {
  let n = 0;
  for (const ch of text) n = (n * 31 + ch.charCodeAt(0)) >>> 0;
  return TINTS[n % TINTS.length];
}

export type GridProps = {
  book: Workbook;
  sheet: Sheet;
  version: number;
  visible: number[];
  range: Range;
  active: Cell;
  edit: GridEdit | null;
  /** Other people, references of the formula being written. */
  outlines: Outline[];
  commented: Map<string, number>;
  canEdit: boolean;
  locale: string;
  w: Words;
  input: React.RefObject<HTMLTextAreaElement | null>;
  onSelect: (a: Cell, b: Cell) => void;
  /** A click while a formula is written; true when it took the reference. */
  onPoint: (x: Range, more: boolean) => boolean;
  onEditStart: (text: string | null) => void;
  onEditText: (text: string) => void;
  onKeyDown: (e: React.KeyboardEvent<HTMLTextAreaElement>) => void;
  onClipboard: (e: React.ClipboardEvent<HTMLTextAreaElement>, kind: "copy" | "cut" | "paste") => void;
  onBlur: () => void;
  onFill: (to: Range) => void;
  onMenu: (left: number, top: number) => void;
  onFilter: (c: number, box: DOMRect) => void;
  onOpenComment: (id: number) => void;
  onFit: (c: number) => void;
  onAddRows: () => void;
  formulas: boolean;
  zoom: number;
  /** Dropdown or checkbox of a validated cell. */
  onChoose: (at: Cell, kind: "list" | "check", box: DOMRect) => void;
  onLink: (at: Cell) => boolean;
};

export function Grid(p: GridProps) {
  const { book, sheet, version, visible, range, active, edit, canEdit, locale, w, input } = p;
  const layout = useLayout(sheet, version, visible);
  const { x, y } = layout;
  const [size, setSize] = useState<{ axis: "r" | "c"; i: number; px: number } | null>(null);
  const [filling, setFilling] = useState<Range | null>(null);
  const [view, setView] = useState({ left: 0, top: 0, w: 1200, h: 700 });
  const box = useRef<HTMLDivElement>(null);
  const read = useCallback(() => {
    const el = box.current;
    if (el) setView({ left: el.scrollLeft, top: el.scrollTop, w: el.clientWidth, h: el.clientHeight });
  }, []);
  useEffect(() => {
    const watch = new ResizeObserver(read);
    watch.observe(box.current!);
    return () => watch.disconnect();
  }, [read]);

  const freeze = sheet.freeze;
  // A frozen part larger than the window would hide everything else.
  const fr = y[Math.min(freeze.rows, sheet.rows.length)] < view.h * 0.7 ? Math.min(freeze.rows, sheet.rows.length) : 0;
  const fc = x[Math.min(freeze.cols, sheet.cols.length)] < view.w * 0.7 ? Math.min(freeze.cols, sheet.cols.length) : 0;
  const r0 = Math.max(fr, at(y, view.top + y[fr]) - 2);
  const r1 = Math.min(sheet.rows.length - 1, at(y, view.top + view.h) + 2);
  const c0 = Math.max(fc, at(x, view.left + x[fc]) - 1);
  const c1 = Math.min(sheet.cols.length - 1, at(x, view.left + view.w) + 1);
  const W = x[x.length - 1];
  const H = y[y.length - 1];

  // Keep the active cell in sight when it moves.
  const { r, c } = active;
  useEffect(() => {
    const el = box.current;
    if (!el || y[r + 1] === undefined || x[c + 1] === undefined) return;
    if (r >= fr) {
      if (y[r] < el.scrollTop + y[fr]) el.scrollTop = y[r] - y[fr];
      else if (y[r + 1] > el.scrollTop + el.clientHeight) el.scrollTop = y[r + 1] - el.clientHeight + 4;
    }
    if (c >= fc) {
      if (x[c] < el.scrollLeft + x[fc]) el.scrollLeft = x[c] - x[fc];
      else if (x[c + 1] > el.scrollLeft + el.clientWidth) el.scrollLeft = x[c + 1] - el.clientWidth + 4;
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only when the active cell changes, not at each edit
  }, [r, c, sheet]);

  function hit(e: { clientX: number; clientY: number }): Cell {
    const el = box.current!;
    const b = el.getBoundingClientRect();
    const [vx, vy] = [(e.clientX - b.left) / p.zoom, (e.clientY - b.top) / p.zoom];
    return { r: at(y, vy < y[fr] ? vy : vy + el.scrollTop), c: at(x, vx < x[fc] ? vx : vx + el.scrollLeft) };
  }
  /** Follows the pointer until it is released, and scrolls near the edges. */
  function follow(e: React.PointerEvent, move: (m: PointerEvent) => void, end?: () => void) {
    const el = box.current!;
    const go = (m: PointerEvent) => {
      const b = el.getBoundingClientRect();
      if (m.clientY > b.bottom - 12) el.scrollTop += 24;
      else if (m.clientY < b.top + 12) el.scrollTop -= 24;
      if (m.clientX > b.right - 12) el.scrollLeft += 40;
      else if (m.clientX < b.left + 12) el.scrollLeft -= 40;
      move(m);
    };
    const stop = () => {
      window.removeEventListener("pointermove", go);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
      end?.();
    };
    window.addEventListener("pointermove", go);
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
    e.preventDefault();
  }
  const focus = () => input.current?.focus({ preventScroll: true });
  const lastR = sheet.rows.length - 1;
  const lastC = sheet.cols.length - 1;

  function pointerDown(e: React.PointerEvent) {
    const target = (e.target as HTMLElement).closest<HTMLElement>("[data-part]");
    const part = target?.dataset.part;
    if (part === "skip") return;
    if (part === "list" || part === "check") {
      const [i, j] = target!.dataset.at!.split(":").map(Number);
      e.preventDefault();
      p.onSelect({ r: i, c: j }, { r: i, c: j });
      if (canEdit) p.onChoose({ r: i, c: j }, part, target!.parentElement!.getBoundingClientRect());
      return;
    }
    if ((e.ctrlKey || e.metaKey) && !part && !edit && p.onLink(hit(e))) return e.preventDefault();
    if (part === "size-c" || part === "size-r") {
      const axis = part === "size-c" ? "c" : "r";
      const i = Number(target!.dataset.i);
      const from = axis === "c" ? e.clientX : e.clientY;
      const old = axis === "c" ? sheet.width(i) : sheet.height(i);
      let px = old;
      follow(
        e,
        (m) => {
          px = Math.max(axis === "c" ? 24 : 16, old + ((axis === "c" ? m.clientX : m.clientY) - from) / p.zoom);
          setSize({ axis, i, px });
        },
        () => {
          setSize(null);
          if (px !== old) book.resize(sheet, axis, i, px);
        },
      );
      return;
    }
    if (e.pointerType === "touch") return; // a finger scrolls; the tap selects (see click)
    if (e.button !== 0) return;
    if (part === "fill") {
      let to: Range | null = null;
      follow(
        e,
        (m) => {
          const h = hit(m);
          const dr = Math.max(h.r - range.r2, range.r1 - h.r, 0);
          const dc = Math.max(h.c - range.c2, range.c1 - h.c, 0);
          to =
            !dr && !dc
              ? null
              : dr >= dc
                ? { ...range, r1: Math.min(range.r1, h.r), r2: Math.max(range.r2, h.r) }
                : { ...range, c1: Math.min(range.c1, h.c), c2: Math.max(range.c2, h.c) };
          setFilling(to);
        },
        () => {
          setFilling(null);
          if (to) p.onFill(to);
        },
      );
      return;
    }
    const start = hit(e);
    const whole = part === "col" ? "c" : part === "row" ? "r" : part === "corner" ? "all" : null;
    const wide = (a: Cell, b: Cell): [Cell, Cell] =>
      whole === "c"
        ? [
            { r: 0, c: a.c },
            { r: lastR, c: b.c },
          ]
        : whole === "r"
          ? [
              { r: a.r, c: 0 },
              { r: b.r, c: lastC },
            ]
          : whole === "all"
            ? [
                { r: 0, c: 0 },
                { r: lastR, c: lastC },
              ]
            : [a, b];
    const [s1, s2] = wide(start, start);
    if (p.onPoint(norm(s1, s2), false)) {
      follow(e, (m) => p.onPoint(norm(...wide(start, hit(m))), true), focus);
      return;
    }
    const from = e.shiftKey ? active : start;
    p.onSelect(...wide(from, start));
    focus();
    follow(e, (m) => p.onSelect(...wide(from, hit(m))));
  }

  const lines = (zone: Range) => {
    const out: React.ReactNode[] = [];
    const [L, T, R, B] = [x[zone.c1], y[zone.r1], x[zone.c2 + 1], y[zone.r2 + 1]];
    if (sheet.plain) return out;
    for (let i = zone.c1; i <= zone.c2; i++)
      out.push(
        <i
          key={`c${i}`}
          className="absolute w-px"
          style={{ left: x[i + 1] - 1, top: T, height: B - T, background: LINE }}
        />,
      );
    for (let i = zone.r1; i <= zone.r2; i++)
      if (y[i + 1] > y[i])
        out.push(
          <i
            key={`r${i}`}
            className="absolute h-px"
            style={{ top: y[i + 1] - 1, left: L, width: R - L, background: LINE }}
          />,
        );
    return out;
  };
  const rect = (q: Range): React.CSSProperties => {
    const [a, b] = [Math.min(q.r2, lastR) + 1, Math.min(q.c2, lastC) + 1];
    return { left: x[q.c1] - 1, top: y[q.r1] - 1, width: x[b] - x[q.c1] + 1, height: y[a] - y[q.r1] + 1 };
  };
  const activeBox = sheet.mergeList().find((m) => inside(m, r, c)) ?? { r1: r, r2: r, c1: c, c2: c };
  const many =
    range.r1 !== activeBox.r1 || range.r2 !== activeBox.r2 || range.c1 !== activeBox.c1 || range.c2 !== activeBox.c2;
  const filterRow = sheet.filter ? sheet.rows.indexOf(sheet.filter.row) : -1;
  const hiddenIn = sheet.filter?.hidden ?? {};

  /** One of the four parts of the window (frozen or not). */
  const zone = (z: Range) => {
    if (z.r2 < z.r1 || z.c2 < z.c1) return null;
    const [L, T] = [x[z.c1], y[z.r1]];
    const over: React.ReactNode[] = [];
    if (many)
      over.push(
        <div
          key="sel"
          className="absolute border"
          style={{ ...rect(range), borderColor: BRAND, background: `${BRAND}14` }}
        />,
      );
    over.push(<div key="act" className="absolute border-2" style={{ ...rect(activeBox), borderColor: BRAND }} />);
    p.outlines.forEach((o, i) =>
      over.push(
        <div
          key={`o${i}`}
          className="absolute border-2"
          style={{ ...rect(o.x), borderColor: o.color, borderStyle: o.dashed ? "dashed" : "solid" }}
        >
          {o.name && (
            <span
              className="absolute end-0 top-full rounded-b px-1 text-[10px] whitespace-nowrap text-white"
              style={{ background: o.color }}
            >
              {o.name}
            </span>
          )}
        </div>,
      ),
    );
    if (filling)
      over.push(
        <div key="fill" className="absolute border border-dashed" style={{ ...rect(filling), borderColor: BRAND }} />,
      );
    const marks: React.ReactNode[] = [];
    p.commented.forEach((id, k) => {
      const [i, j] = k.split(":").map(Number);
      if (inside(z, i, j) && y[i + 1] > y[i])
        marks.push(
          <button
            key={k}
            type="button"
            data-part="skip"
            aria-label={`${a1(i, j)}`}
            onClick={() => p.onOpenComment(id)}
            className="absolute size-3 [clip-path:polygon(0_0,100%_0,100%_100%)]"
            style={{ left: x[j + 1] - 13, top: y[i], background: "#c2410c" }}
          />,
        );
    });
    if (filterRow >= z.r1 && filterRow <= z.r2)
      for (let j = z.c1; j <= z.c2; j++) {
        const v = book.value(sheet, filterRow, j);
        if (v === null || v === "") continue;
        const on = !!hiddenIn[sheet.cols[j]]?.length;
        marks.push(
          <button
            key={`f${j}`}
            type="button"
            data-part="skip"
            aria-label={w.filterOf.replace("{n}", colName(j))}
            title={w.filterOf.replace("{n}", colName(j))}
            onClick={(e) => p.onFilter(j, e.currentTarget.getBoundingClientRect())}
            className="absolute flex size-5 items-center justify-center rounded border"
            style={{
              left: x[j + 1] - 22,
              top: y[filterRow + 1] - 22,
              borderColor: "#d5dbe4",
              background: on ? BRAND : "#fff",
              color: on ? "#fff" : "#3f4a5c",
            }}
          >
            <ListFilter className="size-3" aria-hidden />
          </button>,
        );
      }
    if (canEdit && !edit && inside(z, range.r2, range.c2))
      marks.push(
        <span
          key="handle"
          data-part="fill"
          className="absolute size-2 cursor-crosshair border border-white pointer-coarse:hidden"
          style={{ left: x[range.c2 + 1] - 5, top: y[range.r2 + 1] - 5, background: BRAND }}
        />,
      );
    return (
      <div
        className="absolute overflow-hidden bg-white"
        style={{ left: L, top: T, width: x[z.c2 + 1] - L, height: y[z.r2 + 1] - T }}
      >
        <div className="absolute" style={{ left: -L, top: -T }}>
          {lines(z)}
          <Cells
            book={book}
            sheet={sheet}
            version={version}
            layout={layout}
            r0={z.r1}
            r1={z.r2}
            c0={z.c1}
            c1={z.c2}
            locale={locale}
            formulas={p.formulas}
          />
          <div className="pointer-events-none">{over}</div>
          {marks}
        </div>
      </div>
    );
  };
  const head = "absolute flex items-center justify-center border-[#d5dbe4] text-[11px] select-none";
  /** Button that folds a group, on the header that follows it. */
  const fold = (axis: "r" | "c", i: number) => {
    const g = sheet.rules.groups.find((q) => {
      const m = q.axis === axis && /(\d+|[A-Z]+)$/.exec(axis === "r" ? q.range : q.range.replace(/\d/g, ""));
      return m && (axis === "r" ? m[1] === String(i) : m[1] === colName(i - 1));
    });
    if (!g) return null;
    return (
      <button
        type="button"
        data-part="skip"
        aria-label={`${g.closed ? "+" : "−"} ${g.range}`}
        aria-expanded={!g.closed}
        onClick={() => book.rule(sheet, "groups", { ...g, closed: !g.closed })}
        className="absolute start-0.5 top-0.5 z-10 flex size-3.5 items-center justify-center rounded-sm border border-[#5b6678] bg-white text-[11px] leading-none text-[#17202e]"
      >
        {g.closed ? "+" : "−"}
      </button>
    );
  };
  const colHeads = (a: number, b: number) =>
    Array.from({ length: Math.max(0, b - a + 1) }, (_, k) => a + k)
      .filter((i) => x[i + 1] > x[i])
      .map((i) => (
        <div
          key={i}
          data-part="col"
          className={`${head} border-e border-b ${i >= range.c1 && i <= range.c2 ? "bg-[#dce6fd] font-semibold text-[#1a3fa8]" : "bg-[#eef1f6] text-[#3f4a5c]"}`}
          style={{ left: x[i], top: 0, width: x[i + 1] - x[i], height: HH }}
        >
          {colName(i)}
          {fold("c", i)}
          {canEdit && (
            <span
              data-part="size-c"
              data-i={i}
              onDoubleClick={() => p.onFit(i)}
              className="absolute inset-y-0 -end-1 z-10 w-2 cursor-col-resize touch-none pointer-coarse:w-4"
            />
          )}
        </div>
      ));
  const rowHeads = (a: number, b: number) =>
    Array.from({ length: Math.max(0, b - a + 1) }, (_, k) => a + k)
      .filter((i) => y[i + 1] > y[i])
      .map((i) => (
        <div
          key={i}
          data-part="row"
          className={`${head} border-e border-b ${i >= range.r1 && i <= range.r2 ? "bg-[#dce6fd] font-semibold text-[#1a3fa8]" : "bg-[#eef1f6] text-[#3f4a5c]"}`}
          style={{ top: y[i], left: 0, height: y[i + 1] - y[i], width: HW }}
        >
          {i + 1}
          {fold("r", i)}
          {canEdit && (
            <span
              data-part="size-r"
              data-i={i}
              className="absolute inset-x-0 -bottom-1 z-10 h-2 cursor-row-resize touch-none"
            />
          )}
        </div>
      ));

  const layer = "[grid-area:1/1]";
  // Position of the text field in the window, kept inside it so that the browser never scrolls to reach it.
  const fx = Math.min(Math.max(HW, x[c] - (c < fc ? 0 : view.left)), Math.max(HW, view.w - 60));
  const fy = Math.min(Math.max(HH, y[r] - (r < fr ? 0 : view.top)), Math.max(HH, view.h - 28));
  const s = sheet.cell(r, c)?.s;
  const value = shown(book, sheet, r, c, locale);
  return (
    <div
      dir="ltr"
      style={{ zoom: p.zoom }}
      className="relative min-h-0 min-w-0 flex-1 overflow-hidden bg-[#f6f8fb] text-[13px] text-[#17202e] [color-scheme:light]"
    >
      <div
        ref={box}
        onScroll={read}
        onPointerDown={pointerDown}
        onClick={(e) => {
          const type = (e.nativeEvent as PointerEvent).pointerType;
          const part = (e.target as HTMLElement).closest<HTMLElement>("[data-part]")?.dataset.part;
          if (type !== "touch" || (part && part !== "col" && part !== "row")) return;
          const h = hit(e);
          if (p.onPoint({ r1: h.r, r2: h.r, c1: h.c, c2: h.c }, false)) return;
          if (part === "col") p.onSelect({ r: 0, c: h.c }, { r: lastR, c: h.c });
          else if (part === "row") p.onSelect({ r: h.r, c: 0 }, { r: h.r, c: lastC });
          else if (h.r === r && h.c === c && !edit) {
            p.onEditStart(null);
            focus();
          } else p.onSelect(h, h);
        }}
        onDoubleClick={(e) => {
          if ((e.target as HTMLElement).closest("[data-part]")) return;
          if (!edit) p.onEditStart(null);
        }}
        onContextMenu={(e) => {
          if (!canEdit || edit) return;
          e.preventDefault();
          const h = hit(e);
          const inCells = !(e.target as HTMLElement).closest("[data-part]");
          if (inCells && !inside(range, h.r, h.c)) p.onSelect(h, h);
          p.onMenu(e.clientX, e.clientY);
        }}
        className="absolute inset-0 overflow-auto"
      >
        <div className="relative grid" style={{ width: W + 60, height: H + 60 }}>
          <div className={`relative ${layer}`}>
            {zone({ r1: r0, r2: r1, c1: c0, c2: c1 })}
            {[...sheet.charts.values()].map((ch) => (
              <div key={ch.id} data-part="skip">
                <ChartBox zoom={p.zoom} book={book} sheet={sheet} chart={ch} canEdit={canEdit} locale={locale} w={w} />
              </div>
            ))}
            {canEdit && (
              <button
                type="button"
                data-part="skip"
                className="btn-secondary absolute"
                style={{ left: HW + 8, top: H + 12 }}
                onClick={p.onAddRows}
              >
                {w.moreRows}
              </button>
            )}
          </div>
          <div className={`sticky top-0 z-10 self-start ${layer}`} style={{ height: y[fr], width: W }}>
            {zone({ r1: 0, r2: fr - 1, c1: c0, c2: c1 })}
            {colHeads(c0, c1)}
          </div>
          <div className={`sticky left-0 z-10 justify-self-start ${layer}`} style={{ width: x[fc], height: H }}>
            {zone({ r1: r0, r2: r1, c1: 0, c2: fc - 1 })}
            {rowHeads(r0, r1)}
          </div>
          <div
            className={`sticky top-0 left-0 z-20 self-start justify-self-start ${layer}`}
            style={{
              width: x[fc],
              height: y[fr],
              boxShadow:
                `${fc ? "1px 0 0 #8a94a6" : ""}${fc && fr ? "," : ""}${fr ? "0 1px 0 #8a94a6" : ""}` || undefined,
            }}
          >
            {zone({ r1: 0, r2: fr - 1, c1: 0, c2: fc - 1 })}
            {colHeads(0, fc - 1)}
            {rowHeads(0, fr - 1)}
            <div
              data-part="corner"
              className={`${head} inset-0 border-e border-b bg-[#eef1f6]`}
              style={{ width: HW, height: HH }}
            />
          </div>
          {size && (
            <i
              className="pointer-events-none absolute z-30"
              style={
                size.axis === "c"
                  ? { left: x[size.i] + size.px - 1, top: 0, width: 2, height: H, background: BRAND }
                  : { top: y[size.i] + size.px - 1, left: 0, height: 2, width: W, background: BRAND }
              }
            />
          )}
        </div>
      </div>
      <textarea
        ref={input}
        aria-label={`${w.grid}, ${a1(r, c)} : ${value || w.emptyValue}`}
        readOnly={!canEdit}
        value={edit?.text ?? ""}
        rows={1}
        spellCheck={!!edit && !edit.text.startsWith("=")}
        autoComplete="off"
        onChange={(e) => (edit ? p.onEditText(e.target.value) : p.onEditStart(e.target.value))}
        onKeyDown={p.onKeyDown}
        onCopy={(e) => !edit && p.onClipboard(e, "copy")}
        onCut={(e) => !edit && p.onClipboard(e, "cut")}
        onPaste={(e) => !edit && p.onClipboard(e, "paste")}
        onBlur={p.onBlur}
        style={{
          ...cellCss(s, false),
          textAlign: undefined,
          left: fx,
          top: fy,
          minWidth: x[c + 1] - x[c],
          height: edit?.text.includes("\n") || s?.wrap ? undefined : Math.max(20, y[r + 1] - y[r]),
          minHeight: Math.max(20, y[r + 1] - y[r]),
          maxWidth: view.w - fx - 4,
          background: s?.bg ?? "#fff",
          lineHeight: 1.35,
        }}
        className={`absolute z-20 resize-none overflow-hidden px-1 py-0.5 text-[16px] outline-2 outline-[#1d4ed8] [field-sizing:content] md:text-[13px] ${
          edit ? "" : "pointer-events-none opacity-0"
        }`}
      />
    </div>
  );
}
