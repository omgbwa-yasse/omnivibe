import type { TFunction } from "i18next";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";

import type { Num, WidgetView } from "@/lib/dashboards";

import { RemoveWidget } from "./forms";

type T = TFunction;

const TONE = {
  neutral: "text-fg",
  success: "text-success-text dark:text-green-300",
  warning: "text-warning-text dark:text-amber-300",
  danger: "text-danger-text dark:text-red-300",
} as const;

export const SPAN = { 1: "md:col-span-1", 2: "md:col-span-2", 3: "md:col-span-3", 4: "md:col-span-4" } as const;

const n = (v: Num) => (v === null || v === "" ? null : Number(v));

function fmt(v: Num, unit: string | null, intl: string): string {
  const x = n(v);
  if (x === null || Number.isNaN(x)) return "—";
  const s = new Intl.NumberFormat(intl, { maximumFractionDigits: unit === "count" ? 0 : 2 }).format(x);
  return unit === "percent" ? `${s} %` : unit === "hours" ? `${s} h` : s;
}

/** Trend arrow: green when the change goes the right way for the indicator (direction up/down). */
function Trend({ w, t, intl }: { w: WidgetView; t: T; intl: string }) {
  const now = n(w.value);
  const before = n(w.previous);
  if (now === null || before === null) return <p className="text-sm text-muted">{t("dashboards.noPrevious")}</p>;
  const delta = now - before;
  const good = delta === 0 ? null : delta > 0 === (w.direction === "up");
  const Icon = delta > 0 ? ArrowUpRight : delta < 0 ? ArrowDownRight : Minus;
  const cls = good === null ? "text-muted" : good ? "text-success-text" : "text-danger-text";
  return (
    <p className={`inline-flex items-center gap-1 text-sm ${cls}`}>
      <Icon className="size-4" aria-hidden />
      {delta > 0 ? "+" : ""}
      {fmt(delta, w.unit, intl)} {t("dashboards.vsPrevious", { value: fmt(before, w.unit, intl) })}
    </p>
  );
}

function Bars({ w, intl }: { w: WidgetView; intl: string }) {
  const max = Math.max(1, ...w.series.map(([, v]) => Math.abs(n(v) ?? 0)));
  return (
    <ul className="flex flex-col gap-1.5">
      {w.series.map(([label, v]) => (
        <li key={label} className="grid grid-cols-[minmax(4rem,8rem)_1fr_auto] items-center gap-2 text-sm">
          <span className="truncate text-muted">{label}</span>
          <span className="h-2.5 rounded-full bg-gray-100 dark:bg-gray-800">
            <span
              className="block h-full rounded-full bg-brand"
              style={{ width: `${(Math.abs(n(v) ?? 0) / max) * 100}%` }}
            />
          </span>
          <span className="tabular-nums">{fmt(v, w.unit, intl)}</span>
        </li>
      ))}
    </ul>
  );
}

/** Line drawn in SVG; the same figures are given as a table to screen readers. */
function Line({ w, t, intl }: { w: WidgetView; t: T; intl: string }) {
  const pts = w.series.map(([, v]) => n(v)).filter((v): v is number => v !== null);
  if (pts.length < 2) return <p className="text-sm text-muted">{t("dashboards.notEnoughHistory")}</p>;
  const lo = Math.min(...pts);
  const span = Math.max(...pts) - lo || 1;
  const d = pts.map((v, i) => `${(i / (pts.length - 1)) * 100},${38 - ((v - lo) / span) * 36}`).join(" ");
  return (
    <>
      <svg viewBox="0 0 100 40" preserveAspectRatio="none" className="h-24 w-full" aria-hidden>
        <polyline
          points={d}
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          vectorEffect="non-scaling-stroke"
          className="text-brand"
        />
      </svg>
      <table className="sr-only">
        <tbody>
          {w.series.map(([label, v]) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              <td>{fmt(v, w.unit, intl)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

function Table({ w }: { w: WidgetView }) {
  const rows: Record<string, unknown>[] = w.rows.length ? w.rows : w.series.map(([label, value]) => ({ label, value }));
  if (rows.length === 0) return null;
  const cols = Object.keys(rows[0]).filter((c) => !c.endsWith("_id") && c !== "id");
  return (
    <div className="max-h-64 overflow-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-muted">
            {cols.map((c) => (
              <th key={c} scope="col" className="py-1 pr-3 font-medium">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map((r, i) => (
            <tr key={i}>
              {cols.map((c) => (
                <td key={c} className="py-1 pr-3 tabular-nums">
                  {r[c] === null || r[c] === undefined ? "—" : String(r[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** F04 — one widget, already computed by Django under the reader's rights (RG01, RG04, RG06). */
export function WidgetCard({ w, t, intl, editable }: { w: WidgetView; t: T; intl: string; editable: boolean }) {
  return (
    <section aria-label={w.label} className="card flex h-full flex-col gap-2 p-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h2 className="font-medium">{w.label}</h2>
          <p className="text-xs text-muted">{t(`dashboards.period.${w.period}`)}</p>
        </div>
        {editable && <RemoveWidget id={w.id} label={w.label} />}
      </div>
      {w.status !== "ok" ? (
        <p className="text-sm text-muted">{t(`dashboards.status.${w.status}`)}</p>
      ) : (
        <>
          {(w.shape === "kpi" || w.shape === "trend") && (
            <p className={`text-3xl font-semibold tabular-nums ${TONE[w.tone]}`}>{fmt(w.value, w.unit, intl)}</p>
          )}
          {w.shape === "trend" && <Trend w={w} t={t} intl={intl} />}
          {w.shape === "bar" && <Bars w={w} intl={intl} />}
          {w.shape === "line" && <Line w={w} t={t} intl={intl} />}
          {w.shape === "table" && <Table w={w} />}
          {n(w.target) !== null && (
            <p className="text-xs text-muted">{t("dashboards.target", { value: fmt(w.target, w.unit, intl) })}</p>
          )}
          {w.tone !== "neutral" && <span className="sr-only">{t(`dashboards.tone.${w.tone}`)}</span>}
        </>
      )}
    </section>
  );
}
