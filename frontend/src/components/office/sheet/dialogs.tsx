"use client";

import { Plus, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";

import { Dialog } from "../dialog";
import { fill } from "../text";
import { colName, parseRange, rangeName, type Range } from "./address";
import { formatValue } from "./format";
import { FRENCH, FUNCTIONS } from "./formula";
import type { MoreWords } from "./more-words";
import type { Sheet, Workbook } from "./model";
import { CF_KINDS, DV_KINDS, type Cf, type Dv } from "./rules";
import { columnStats, PIVOT_FNS, pivotTable, removeDuplicates, splitColumn, validName, type Pivot } from "./tools";
import { hasHeader, shown } from "./view";

export type SheetAsk =
  | "cf"
  | "dv"
  | "sort"
  | "dupes"
  | "split"
  | "stats"
  | "pivot"
  | "names"
  | "protect"
  | "format"
  | "note"
  | "link"
  | "functions"
  | "keys";
type Common = {
  book: Workbook;
  sheet: Sheet;
  range: Range;
  locale: string;
  x: MoreWords;
  onClose: () => void;
  onSay: (text: string) => void;
};

const newId = () => Math.random().toString(36).slice(2, 9);
const LOCAL = Object.fromEntries(Object.entries(FRENCH).map(([fr, en]) => [en, fr]));
const Row = ({ label, children }: { label: string; children: React.ReactNode }) => (
  <label className="grid gap-1 text-sm">
    {label}
    {children}
  </label>
);
const Swatch = ({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) => (
  <label className="flex items-center gap-2 text-sm">
    <input type="color" value={value} onChange={(e) => onChange(e.target.value)} className="h-8 w-10" />
    {label}
  </label>
);
/** Range typed by a person; keeps the last valid one. */
function RangeField({ value, onChange, label }: { value: string; onChange: (v: string) => void; label: string }) {
  return (
    <Row label={label}>
      <input
        className="input"
        defaultValue={value}
        onBlur={(e) => {
          const r = parseRange(e.target.value);
          if (r) onChange(rangeName(r));
          e.target.value = r ? rangeName(r) : value;
        }}
      />
    </Row>
  );
}
const Rules = ({
  items,
  empty,
  remove,
  onRemove,
  onEdit,
}: {
  items: { id: string; label: string; swatch?: string }[];
  empty: string;
  remove: string;
  onRemove: (id: string) => void;
  onEdit?: (id: string) => void;
}) =>
  items.length ? (
    <ul className="divide-y divide-line rounded-md border border-line text-sm">
      {items.map((i) => (
        <li key={i.id} className="flex items-center gap-2 px-2 py-1.5">
          {i.swatch && <span aria-hidden className="size-4 rounded-sm" style={{ background: i.swatch }} />}
          {onEdit ? (
            <button
              type="button"
              className="min-w-0 flex-1 truncate text-start hover:underline"
              onClick={() => onEdit(i.id)}
            >
              {i.label}
            </button>
          ) : (
            <span className="min-w-0 flex-1 truncate">{i.label}</span>
          )}
          <button
            type="button"
            aria-label={`${remove} ${i.label}`}
            title={remove}
            onClick={() => onRemove(i.id)}
            className="p-1.5"
          >
            <Trash2 className="size-4" aria-hidden />
          </button>
        </li>
      ))}
    </ul>
  ) : (
    <p className="text-sm text-muted">{empty}</p>
  );

export function SheetDialogs({
  ask,
  sources,
  onWrite,
  onFunction,
  onCreated,
  ...p
}: Common & {
  ask: SheetAsk;
  /** Table proposed for a pivot table, and the cell at work. */
  sources: { table: Range; r: number; c: number };
  onWrite: (text: string) => void;
  onFunction: (name: string) => void;
  onCreated: (sheet: string) => void;
}) {
  const { x, onClose } = p;
  const titles: Record<SheetAsk, string> = {
    cf: x.cond,
    dv: x.validation,
    sort: x.sortRange,
    dupes: x.dupes,
    split: x.split,
    stats: x.stats,
    pivot: x.pivot,
    names: x.names,
    protect: x.protect,
    format: x.customFormat,
    note: x.note,
    link: x.link,
    functions: x.allFunctions,
    keys: x.shortcuts,
  };
  return (
    <Dialog title={titles[ask].replace("…", "")} closeLabel={x.close} onClose={onClose}>
      {ask === "cf" && <Conditions {...p} />}
      {ask === "dv" && <Validation {...p} />}
      {ask === "sort" && <Sorting {...p} />}
      {ask === "dupes" && <Duplicates {...p} />}
      {ask === "split" && <Split {...p} />}
      {ask === "stats" && <Stats {...p} />}
      {ask === "pivot" && <PivotForm {...p} table={sources.table} onCreated={onCreated} />}
      {ask === "names" && <Names {...p} />}
      {ask === "protect" && <Protection {...p} />}
      {ask === "functions" && <Functions {...p} onFunction={onFunction} />}
      {ask === "keys" && <Keys locale={p.locale} />}
      {ask === "format" && (
        <Ask
          label={x.customHelp}
          ok={x.apply}
          value={p.sheet.cell(sources.r, sources.c)?.s?.fmt ?? ""}
          onOk={(v) => (onClose(), p.book.style(p.sheet, p.range, { fmt: v || undefined }))}
        />
      )}
      {ask === "note" && (
        <Ask
          label={x.noteAsk}
          ok={x.save}
          value={p.sheet.cell(sources.r, sources.c)?.n ?? ""}
          long
          onOk={(v) => (onClose(), p.book.note(p.sheet, sources.r, sources.c, v))}
        />
      )}
      {ask === "link" && (
        <form
          className="grid gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const raw = String(f.get("url")).trim();
            const url = /^(https?:|mailto:)/i.test(raw) ? raw : `https://${raw}`;
            const text = String(f.get("text")).trim();
            onClose();
            const q = (t: string) => t.replace(/"/g, '""');
            if (raw) onWrite(text && text !== url ? `=HYPERLINK("${q(url)}","${q(text)}")` : url);
          }}
        >
          <Row label={x.linkUrl}>
            <input name="url" className="input" autoFocus placeholder="https://" />
          </Row>
          <Row label={x.linkText}>
            <input
              name="text"
              className="input"
              defaultValue={shown(p.book, p.sheet, sources.r, sources.c, p.locale)}
            />
          </Row>
          <button className="btn-primary justify-self-start">{x.apply}</button>
        </form>
      )}
    </Dialog>
  );
}

function Ask({
  label,
  ok,
  value,
  long,
  onOk,
}: {
  label: string;
  ok: string;
  value: string;
  long?: boolean;
  onOk: (v: string) => void;
}) {
  return (
    <form
      className="grid gap-3"
      onSubmit={(e) => (e.preventDefault(), onOk(String(new FormData(e.currentTarget).get("v"))))}
    >
      <Row label={label}>
        {long ? (
          <textarea name="v" className="input" rows={4} defaultValue={value} maxLength={2000} autoFocus />
        ) : (
          <input name="v" className="input" defaultValue={value} maxLength={120} autoFocus />
        )}
      </Row>
      <button className="btn-primary justify-self-start">{ok}</button>
    </form>
  );
}

const TWO = new Set(["between"]);
const NO_VALUE = new Set(["empty", "filled", "dup", "unique", "today", "before", "after", "scale"]);
function Conditions({ book, sheet, range, x }: Common) {
  const blank = (): Cf => ({ id: newId(), range: rangeName(range), kind: "gt", a: "", bg: "#dcf5e3" });
  const [r, setR] = useState<Cf>(blank);
  const set = (patch: Partial<Cf>) => setR((o) => ({ ...o, ...patch }));
  const label = (k: string) => (k === "today" ? x.isToday : x[k as "gt"]);
  return (
    <div className="grid gap-4">
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const a = r.kind === "formula" && r.a && !r.a.startsWith("=") ? `=${r.a}` : r.a;
          book.rule(sheet, "cf", r.kind === "scale" ? { ...r, a: r.a || "#ffffff", b: r.b || "#57bb8a" } : { ...r, a });
          setR(blank());
        }}
      >
        <RangeField key={r.id} label={x.range} value={r.range} onChange={(v) => set({ range: v })} />
        <Row label={x.when}>
          <select
            className="input"
            value={r.kind}
            onChange={(e) => set({ kind: e.target.value as Cf["kind"], a: "", b: "" })}
          >
            {CF_KINDS.map((k) => (
              <option key={k} value={k}>
                {label(k)}
              </option>
            ))}
          </select>
        </Row>
        {!NO_VALUE.has(r.kind) && (
          <Row label={r.kind === "formula" ? x.formulaHelp : x.value}>
            <input className="input" required value={r.a ?? ""} onChange={(e) => set({ a: e.target.value })} />
          </Row>
        )}
        {TWO.has(r.kind) && (
          <Row label={x.value2}>
            <input className="input" required value={r.b ?? ""} onChange={(e) => set({ b: e.target.value })} />
          </Row>
        )}
        <div className="flex flex-wrap gap-4">
          {r.kind === "scale" ? (
            <>
              <Swatch label={x.lowColor} value={r.a || "#ffffff"} onChange={(a) => set({ a })} />
              <Swatch label={x.highColor} value={r.b || "#57bb8a"} onChange={(b) => set({ b })} />
            </>
          ) : (
            <>
              <Swatch label={x.sample} value={r.bg ?? "#ffffff"} onChange={(bg) => set({ bg })} />
              <Swatch label={x.textColor} value={r.color ?? "#17202e"} onChange={(color) => set({ color })} />
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={!!r.bold} onChange={(e) => set({ bold: e.target.checked })} />
                {x.boldToo}
              </label>
            </>
          )}
        </div>
        <button className="btn-primary justify-self-start">
          {sheet.rules.cf.some((q) => q.id === r.id) ? x.save : x.addRule}
        </button>
      </form>
      <section className="grid gap-2">
        <h3 className="text-sm font-semibold">{x.rules}</h3>
        <Rules
          items={sheet.rules.cf.map((q) => ({
            id: q.id,
            label: `${q.range} : ${label(q.kind)}${NO_VALUE.has(q.kind) ? "" : ` ${q.a}`}${q.b && TWO.has(q.kind) ? ` ${x.value2} ${q.b}` : ""}`,
            swatch: q.kind === "scale" ? q.b : (q.bg ?? q.color),
          }))}
          empty={x.noRules}
          remove={x.delete}
          onEdit={(id) => setR(sheet.rules.cf.find((q) => q.id === id)!)}
          onRemove={(id) =>
            book.set(
              sheet,
              "cf",
              sheet.rules.cf.filter((q) => q.id !== id),
            )
          }
        />
      </section>
    </div>
  );
}

const day = (n: number | undefined) =>
  n === undefined ? "" : new Date(Date.UTC(1899, 11, 30) + n * 86_400_000).toISOString().slice(0, 10);
const serial = (v: string) => Math.round((Date.parse(`${v}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 86_400_000);
function Validation({ book, sheet, range, x }: Common) {
  const here = sheet.rules.dv.find((q) => q.range === rangeName(range));
  const blank = (): Dv => ({ id: newId(), range: rangeName(range), kind: "list", list: [], strict: true });
  const [r, setR] = useState<Dv>(() => here ?? blank());
  const set = (patch: Partial<Dv>) => setR((o) => ({ ...o, ...patch }));
  const names: Record<Dv["kind"], string> = {
    list: x.list,
    check: x.check,
    number: x.numberKind,
    integer: x.integer,
    date: x.dateKind,
    email: x.emailKind,
    url: x.urlKind,
    length: x.length,
  };
  const limits = r.kind === "number" || r.kind === "integer" || r.kind === "date" || r.kind === "length";
  return (
    <div className="grid gap-4">
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const list = (r.list ?? []).map((v) => v.trim()).filter(Boolean);
          if (r.kind === "list" && !list.length) return;
          book.rule(sheet, "dv", { ...r, list: r.kind === "list" ? list.slice(0, 500) : undefined });
          setR(blank());
        }}
      >
        <RangeField key={r.id} label={x.range} value={r.range} onChange={(v) => set({ range: v })} />
        <Row label={x.accept}>
          <select
            className="input"
            value={r.kind}
            onChange={(e) => set({ kind: e.target.value as Dv["kind"], a: undefined, b: undefined })}
          >
            {DV_KINDS.map((k) => (
              <option key={k} value={k}>
                {names[k]}
              </option>
            ))}
          </select>
        </Row>
        {r.kind === "list" && (
          <Row label={x.choices}>
            <textarea
              className="input"
              rows={5}
              required
              value={(r.list ?? []).join("\n")}
              onChange={(e) => set({ list: e.target.value.split("\n") })}
            />
          </Row>
        )}
        {limits && (
          <div className="grid grid-cols-2 gap-3">
            {(["a", "b"] as const).map((k) => (
              <Row key={k} label={k === "a" ? x.min : x.max}>
                <input
                  type={r.kind === "date" ? "date" : "number"}
                  step="any"
                  className="input"
                  value={r.kind === "date" ? day(r[k]) : (r[k] ?? "")}
                  onChange={(e) =>
                    set({
                      [k]: !e.target.value
                        ? undefined
                        : r.kind === "date"
                          ? serial(e.target.value)
                          : Number(e.target.value),
                    })
                  }
                />
              </Row>
            ))}
          </div>
        )}
        <Row label={x.help}>
          <input
            className="input"
            maxLength={200}
            value={r.help ?? ""}
            onChange={(e) => set({ help: e.target.value || undefined })}
          />
        </Row>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={!!r.strict} onChange={(e) => set({ strict: e.target.checked })} />
          {x.refuse}
        </label>
        <button className="btn-primary justify-self-start">
          {sheet.rules.dv.some((q) => q.id === r.id) ? x.save : x.addRule}
        </button>
      </form>
      <Rules
        items={sheet.rules.dv.map((q) => ({
          id: q.id,
          label: `${q.range} : ${names[q.kind]}${q.list ? ` (${q.list.join(", ")})` : ""}`,
        }))}
        empty={x.noRules}
        remove={x.delete}
        onEdit={(id) => setR(sheet.rules.dv.find((q) => q.id === id)!)}
        onRemove={(id) =>
          book.set(
            sheet,
            "dv",
            sheet.rules.dv.filter((q) => q.id !== id),
          )
        }
      />
    </div>
  );
}

const titleOf = (p: Common, c: number, head: boolean) =>
  (head && shown(p.book, p.sheet, p.range.r1, c, p.locale)) || colName(c);
function useHead(p: Common) {
  const [head, setHead] = useState(() => hasHeader(p.book, p.sheet, p.range));
  const box = (
    <label className="flex items-center gap-2 text-sm">
      <input type="checkbox" checked={head} onChange={(e) => setHead(e.target.checked)} />
      {p.x.headerRow}
    </label>
  );
  return [head, box] as const;
}
const span = (a: number, b: number) => Array.from({ length: Math.max(0, b - a + 1) }, (_, i) => a + i);

function Sorting(p: Common) {
  const { book, sheet, range, x, onClose } = p;
  const [head, box] = useHead(p);
  const [by, setBy] = useState([{ c: range.c1, down: false }]);
  return (
    <form
      className="grid gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        onClose();
        book.sort(sheet, { ...range, r1: range.r1 + (head ? 1 : 0) }, by);
      }}
    >
      <p className="text-sm text-muted">{rangeName(range)}</p>
      {box}
      {by.map((k, i) => (
        <div key={i} className="flex gap-2">
          <select
            className="input flex-1"
            value={k.c}
            onChange={(e) => setBy(by.map((q, j) => (j === i ? { ...q, c: Number(e.target.value) } : q)))}
          >
            {span(range.c1, range.c2).map((c) => (
              <option key={c} value={c}>
                {titleOf(p, c, head)}
              </option>
            ))}
          </select>
          <select
            className="input w-28"
            value={k.down ? "1" : ""}
            onChange={(e) => setBy(by.map((q, j) => (j === i ? { ...q, down: !!e.target.value } : q)))}
          >
            <option value="">{x.asc}</option>
            <option value="1">{x.desc}</option>
          </select>
          {i > 0 && (
            <button
              type="button"
              aria-label={x.delete}
              onClick={() => setBy(by.filter((_, j) => j !== i))}
              className="p-2"
            >
              <Trash2 className="size-4" aria-hidden />
            </button>
          )}
        </div>
      ))}
      <div className="flex gap-2">
        <button className="btn-primary">{x.apply}</button>
        {by.length <= range.c2 - range.c1 && (
          <button type="button" className="btn-secondary" onClick={() => setBy([...by, { c: range.c1, down: false }])}>
            <Plus className="size-4" aria-hidden />
            {x.thenBy}
          </button>
        )}
      </div>
    </form>
  );
}

function Duplicates(p: Common) {
  const { book, sheet, range, x, onClose, onSay } = p;
  const [head, box] = useHead(p);
  const all = span(range.c1, range.c2);
  const [cols, setCols] = useState(new Set(all));
  return (
    <form
      className="grid gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        onClose();
        onSay(fill(x.dupesDone, { n: removeDuplicates(book, sheet, range, [...cols], head) }));
      }}
    >
      <p className="text-sm text-muted">{rangeName(range)}</p>
      {box}
      <fieldset className="grid gap-1">
        <legend className="mb-1 text-sm">{x.dupesIn}</legend>
        {all.map((c) => (
          <label key={c} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={cols.has(c)}
              onChange={(e) => {
                const next = new Set(cols);
                if (e.target.checked) next.add(c);
                else next.delete(c);
                setCols(next);
              }}
            />
            {titleOf(p, c, head)}
          </label>
        ))}
      </fieldset>
      <button className="btn-primary justify-self-start" disabled={!cols.size}>
        {x.apply}
      </button>
    </form>
  );
}

function Split({ book, sheet, range, locale, x, onClose, onSay }: Common) {
  return (
    <Ask
      label={x.splitBy}
      ok={x.apply}
      value=""
      onOk={(sep) => {
        onClose();
        if (splitColumn(book, sheet, range, sep, locale) < 2) onSay(x.splitNone);
      }}
    />
  );
}

function Stats({ book, sheet, range, locale, x }: Common) {
  const last = sheet.used().rows - 1;
  const one = range.r1 === range.r2;
  const s = columnStats(book, sheet, range.c1, one ? 0 : range.r1, one ? last : Math.min(range.r2, last), locale);
  const fmt = sheet.cell(range.r2, range.c1)?.s?.fmt ?? "#,##0.##";
  const n = (v: number) => formatValue(v, fmt, locale);
  const rows: [string, string][] = [
    [x.sFilled, String(s.filled)],
    [x.sEmpty, String(s.empty)],
    [x.sUnique, String(s.unique)],
    ...(s.numbers
      ? ([
          [x.sSum, n(s.sum)],
          [x.sMean, n(s.mean)],
          [x.sMedian, n(s.median)],
          [x.min, n(s.min)],
          [x.max, n(s.max)],
        ] as [string, string][])
      : []),
  ];
  const most = s.top[0]?.[1] ?? 1;
  return (
    <div className="grid gap-4 text-sm">
      <dl className="grid grid-cols-[1fr_auto] gap-x-6 gap-y-1.5 tabular-nums">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt>{k}</dt>
            <dd className="text-end font-medium">{v}</dd>
          </div>
        ))}
      </dl>
      <section>
        <h3 className="mb-2 font-semibold">{x.sTop}</h3>
        <ul className="grid gap-1">
          {s.top.map(([label, count]) => (
            <li key={label} className="grid grid-cols-[8rem_1fr_2.5rem] items-center gap-2">
              <span className="truncate">{label}</span>
              <span className="h-2.5 rounded-sm bg-brand" style={{ width: `${(count / most) * 100}%` }} aria-hidden />
              <span className="text-end tabular-nums">{count}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function PivotForm(p: Common & { table: Range; onCreated: (sheet: string) => void }) {
  const { book, sheet, locale, x, onClose, onSay, onCreated } = p;
  const old = sheet.pivot;
  const [spec, setSpec] = useState<Pivot>(
    () =>
      old ?? {
        sheet: sheet.name,
        range: rangeName(p.table),
        rows: [0],
        cols: null,
        value: Math.max(0, p.table.c2 - p.table.c1),
        fn: "sum",
      },
  );
  const set = (patch: Partial<Pivot>) => setSpec((o) => ({ ...o, ...patch }));
  const source = book.byName(spec.sheet);
  const z = parseRange(spec.range);
  const fields = source && z ? span(z.c1, z.c2).map((c) => shown(book, source, z.r1, c, locale) || colName(c)) : [];
  const preview = useMemo(() => pivotTable(book, spec, locale, x.total), [book, spec, locale, x]);
  return (
    <form
      className="grid gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (!preview) return onSay(x.pivotGone);
        onClose();
        const id = old ? sheet.id : book.addSheet(x.pivotName);
        writePivot(book, book.byId(id)!, spec, preview);
        onCreated(id);
      }}
    >
      <p className="text-sm text-muted">
        {x.pivotSource} : {spec.sheet}
      </p>
      <RangeField
        label={x.range}
        value={spec.range}
        onChange={(v) => set({ range: v, rows: [0], cols: null, value: 0 })}
      />
      <fieldset className="grid gap-1">
        <legend className="mb-1 text-sm">{x.pivotRows}</legend>
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {fields.map((f, i) => (
            <label key={i} className="flex items-center gap-1.5 text-sm">
              <input
                type="checkbox"
                checked={spec.rows.includes(i)}
                onChange={(e) => set({ rows: e.target.checked ? [...spec.rows, i] : spec.rows.filter((q) => q !== i) })}
              />
              {f}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="grid gap-3 sm:grid-cols-3">
        <Row label={x.pivotCols}>
          <select
            className="input"
            value={spec.cols ?? ""}
            onChange={(e) => set({ cols: e.target.value === "" ? null : Number(e.target.value) })}
          >
            <option value="">{x.pivotNone}</option>
            {fields.map((f, i) => (
              <option key={i} value={i}>
                {f}
              </option>
            ))}
          </select>
        </Row>
        <Row label={x.pivotValue}>
          <select className="input" value={spec.value} onChange={(e) => set({ value: Number(e.target.value) })}>
            {fields.map((f, i) => (
              <option key={i} value={i}>
                {f}
              </option>
            ))}
          </select>
        </Row>
        <Row label={x.pivotFn}>
          <select className="input" value={spec.fn} onChange={(e) => set({ fn: e.target.value as Pivot["fn"] })}>
            {PIVOT_FNS.map((f) => (
              <option key={f} value={f}>
                {x[f]}
              </option>
            ))}
          </select>
        </Row>
      </div>
      {preview && (
        <div className="max-h-52 overflow-auto rounded-md border border-line">
          <table className="w-full text-sm tabular-nums">
            <tbody>
              {preview.slice(0, 12).map((row, i) => (
                <tr key={i} className={i ? "" : "bg-gray-100 font-semibold dark:bg-gray-800"}>
                  {row.slice(0, 12).map((v, j) => (
                    <td key={j} className={`px-2 py-1 ${typeof v === "number" ? "text-end" : ""}`}>
                      {typeof v === "number" ? v.toLocaleString(locale) : v}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <button className="btn-primary justify-self-start" disabled={!preview}>
        {old ? x.save : x.apply}
      </button>
    </form>
  );
}
/** Writes the result in its sheet, over the previous one. */
export function writePivot(book: Workbook, s: Sheet, spec: Pivot, table: (string | number)[][]) {
  const source = book.byName(spec.sheet);
  const z = parseRange(spec.range);
  const fmt = (spec.fn !== "count" && source && z && source.cell(z.r1 + 1, z.c1 + spec.value)?.s?.fmt) || "#,##0.##";
  book.change(() => {
    const used = s.used();
    if (used.rows) book.style(s, { r1: 0, c1: 0, r2: used.rows - 1, c2: used.cols - 1 }, null);
    if (used.rows) book.clear(s, { r1: 0, c1: 0, r2: used.rows - 1, c2: used.cols - 1 });
    book.addTo(s, table.length, Math.max(...table.map((r) => r.length)));
    table.forEach((row, r) =>
      row.forEach((v, c) => {
        const edge = r === 0 || r === table.length - 1;
        if (v !== "" || edge)
          book.write(s, r, c, {
            v,
            s: {
              ...(edge ? { b: true } : {}),
              ...(r === 0 ? { bg: "#dbeafe" } : {}),
              ...(typeof v === "number" ? { fmt } : {}),
            },
          });
      }),
    );
    book.set(s, "pivot", spec);
    book.set(s, "freeze", { rows: 1, cols: 0 });
  });
}

function Names({ book, sheet, range, x }: Common) {
  const [bad, setBad] = useState(false);
  const quoted = /^[\p{L}_][\p{L}\p{N}_]*$/u.test(sheet.name) ? sheet.name : `'${sheet.name.replace(/'/g, "''")}'`;
  return (
    <div className="grid gap-4">
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          const name = String(f.get("name")).trim();
          const at = parseRange(String(f.get("range")));
          if (!validName(name) || !at) return setBad(true);
          setBad(false);
          book.change(() => book.names.set(name, `${quoted}!${rangeName(at)}`));
          e.currentTarget.reset();
        }}
      >
        <Row label={x.name}>
          <input name="name" className="input" maxLength={60} required autoFocus />
        </Row>
        <Row label={x.range}>
          <input name="range" className="input" defaultValue={rangeName(range)} />
        </Row>
        {bad && (
          <p role="alert" className="text-sm text-danger-text">
            {x.nameBad}
          </p>
        )}
        <button className="btn-primary justify-self-start">{x.save}</button>
      </form>
      <Rules
        items={[...book.names].map(([k, v]) => ({ id: k, label: `${k} = ${v}` }))}
        empty={x.noRules}
        remove={x.delete}
        onRemove={(id) => book.change(() => book.names.delete(id))}
      />
    </div>
  );
}

function Protection({ book, sheet, range, x }: Common) {
  return (
    <div className="grid gap-4">
      <p className="text-sm text-muted">{x.protectHelp}</p>
      <form
        className="grid gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          const at = parseRange(String(f.get("range")));
          if (at)
            book.rule(sheet, "protect", {
              id: newId(),
              range: rangeName(at),
              by: book.me,
              note: String(f.get("note")).trim() || undefined,
            });
        }}
      >
        <Row label={x.range}>
          <input name="range" className="input" defaultValue={rangeName(range)} />
        </Row>
        <Row label={x.protectNote}>
          <input name="note" className="input" maxLength={120} />
        </Row>
        <button className="btn-primary justify-self-start">{x.save}</button>
      </form>
      <Rules
        items={sheet.rules.protect.map((q) => ({
          id: q.id,
          label: `${q.range} – ${fill(x.protectedBy, { n: q.by })}${q.note ? ` (${q.note})` : ""}`,
        }))}
        empty={x.noRules}
        remove={x.delete}
        onRemove={(id) =>
          book.set(
            sheet,
            "protect",
            sheet.rules.protect.filter((q) => q.id !== id),
          )
        }
      />
    </div>
  );
}

function Functions({ locale, x, onFunction, onClose }: Common & { onFunction: (name: string) => void }) {
  const [q, setQ] = useState("");
  const list = FUNCTIONS.map((f) => (locale === "en" ? f : (LOCAL[f] ?? f)))
    .filter((f) => f.includes(q.toUpperCase()))
    .sort();
  return (
    <div className="grid gap-3">
      <input
        className="input"
        autoFocus
        placeholder={x.searchFunction}
        aria-label={x.searchFunction}
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      <div className="grid max-h-80 grid-cols-2 gap-1 overflow-y-auto sm:grid-cols-3">
        {list.map((f) => (
          <button
            key={f}
            type="button"
            className="truncate rounded-md px-2 py-1.5 text-start text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
            onClick={() => (onClose(), onFunction(f))}
          >
            {f}
          </button>
        ))}
      </div>
    </div>
  );
}

const KEYS: [string, string, string][] = [
  ["Ctrl + C / X / V", "Copier, couper, coller", "Copy, cut, paste"],
  ["Ctrl + Maj + V", "Coller les valeurs seulement", "Paste values only"],
  ["Ctrl + Z / Y", "Annuler, rétablir", "Undo, redo"],
  ["Ctrl + B / I / U", "Gras, italique, souligné", "Bold, italic, underline"],
  ["Ctrl + D / R", "Recopier vers le bas, vers la droite", "Fill down, fill right"],
  ["Ctrl + ;", "Date du jour", "Today's date"],
  ["Ctrl + K", "Insérer un lien", "Insert a link"],
  ["Ctrl + F", "Rechercher et remplacer", "Find and replace"],
  ["Ctrl + A", "Sélectionner le tableau, puis la feuille", "Select the table, then the sheet"],
  ["Ctrl + flèches", "Aller au bord du tableau", "Go to the edge of the table"],
  ["F2", "Modifier la cellule", "Edit the cell"],
  ["Alt + Entrée", "Nouvelle ligne dans la cellule", "New line in the cell"],
  ["Espace", "Cocher ou décocher", "Check or uncheck"],
  ["Maj + F2", "Note de la cellule", "Cell note"],
];
const Keys = ({ locale }: { locale: string }) => (
  <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
    {KEYS.map(([k, fr, en]) => (
      <div key={k} className="contents">
        <dt>
          <kbd className="rounded border border-line px-1.5 py-0.5">{k}</kbd>
        </dt>
        <dd>{locale === "en" ? en : fr}</dd>
      </div>
    ))}
  </dl>
);
