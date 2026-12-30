"use client";

import { GripHorizontal, Settings2, Trash2 } from "lucide-react";
import { useState } from "react";

import { fill } from "../text";
import { Menu } from "../toolbar";
import { parseRange, rangeName } from "./address";
import { formatValue } from "./format";
import type { Chart, Sheet, Workbook } from "./model";
import { shown } from "./view";
import { moreWords } from "./more-words";
import { sheetWords, type Words } from "./words";

/** Fixed order, checked for colour-blind readers. The sheet always has a light background, so has the chart. */
export const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const INK = "#17202e";
const SOFT = "#5b6678";
const GRID = "#e3e8ef";

export type ChartData = {
  labels: string[];
  series: { name: string; values: (number | null)[]; fmt?: string }[];
  xs?: (number | null)[];
};

/** Titles come from the first row and the first column when they hold texts. */
export function chartData(book: Workbook, s: Sheet, chart: Chart, locale: string, w: Words): ChartData {
  const x = parseRange(chart.range);
  if (!x) return { labels: [], series: [] };
  const val = (r: number, c: number) => book.value(s, r, c);
  const isNum = (r: number, c: number) => typeof val(r, c) === "number";
  const one = x.c1 === x.c2;
  const head = x.r2 > x.r1 && !isNum(x.r1, one ? x.c1 : x.c1 + 1);
  const r1 = head ? x.r1 + 1 : x.r1;
  let named = !one;
  const cloud = chart.type === "scatter";
  // Two columns of numbers: the first one is a label only when it is a date.
  if (named && isNum(r1, x.c1) && !/[ymd]/.test(s.cell(r1, x.c1)?.s?.fmt ?? "") && !head && !cloud) named = false;
  const rows = Array.from({ length: Math.min(x.r2, s.rows.length - 1) - r1 + 1 }, (_, i) => r1 + i).slice(0, 500);
  const series = [];
  for (let c = named ? x.c1 + 1 : x.c1; c <= x.c2; c++) {
    const values = rows.map((r) => (isNum(r, c) ? (val(r, c) as number) : null));
    if (values.some((v) => v !== null))
      series.push({
        name: head ? shown(book, s, x.r1, c, locale) : `${w.series} ${series.length + 1}`,
        values,
        fmt: s.cell(r1, c)?.s?.fmt,
      });
  }
  return {
    xs: rows.map((r) => (isNum(r, x.c1) ? (val(r, x.c1) as number) : null)),
    labels: rows.map((r) => (named ? shown(book, s, r, x.c1, locale) : String(r - r1 + 1))),
    series: series.slice(0, 8),
  };
}

function ticks(min: number, max: number): number[] {
  const span = max - min || 1;
  const raw = span / 4;
  const p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= raw)!;
  const out = [];
  for (let v = Math.floor(min / step) * step; v < max + step * 0.999; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}

export function chartTypes(locale: string): [Chart["type"], string][] {
  const w = sheetWords(locale);
  const x = moreWords(locale);
  return [
    ["bar", w.bars],
    ["stack", x.stack],
    ["hbar", x.hbar],
    ["line", w.lines],
    ["area", w.areas],
    ["scatter", x.scatter],
    ["pie", w.pie],
    ["donut", x.donut],
  ];
}

/** Drawing of a chart; also used on the slides and in print. */
export function ChartView({
  type,
  data,
  width,
  height,
  locale,
  other,
}: {
  type: Chart["type"];
  data: ChartData;
  width: number;
  height: number;
  locale: string;
  other: string;
}) {
  const [over, setOver] = useState<number | null>(null);
  const { labels, series } = data;
  const short = (v: number) => v.toLocaleString(locale, { notation: "compact", maximumFractionDigits: 1 });
  const legend = (names: string[]) => (
    <ul className="flex flex-wrap justify-center gap-x-3 px-2 text-[11px]" style={{ color: INK }}>
      {names.map((n, i) => (
        <li key={i} className="flex items-center gap-1">
          <span aria-hidden className="size-2.5 rounded-sm" style={{ background: SERIES[i] }} />
          {n}
        </li>
      ))}
    </ul>
  );

  if (type === "pie" || type === "donut") {
    const s = series[0];
    let parts = labels.map((label, i) => ({ label, v: Math.max(0, s.values[i] ?? 0) })).filter((p) => p.v > 0);
    // Past eight colours, the smallest parts are added up.
    if (parts.length > 8) {
      const sorted = [...parts].sort((a, b) => b.v - a.v);
      const kept = new Set(sorted.slice(0, 7));
      parts = [...parts.filter((p) => kept.has(p)), { label: other, v: sorted.slice(7).reduce((a, p) => a + p.v, 0) }];
    }
    const total = parts.reduce((a, p) => a + p.v, 0) || 1;
    const h = height - 24;
    const R = Math.min(width * 0.32, h / 2 - 22);
    const [cx, cy] = [width / 2, h / 2];
    const starts = parts.map((_, i) => parts.slice(0, i).reduce((a, p) => a + p.v, 0) / total);
    const pt = (t: number, r: number) => [cx + r * Math.sin(t * 2 * Math.PI), cy - r * Math.cos(t * 2 * Math.PI)];
    return (
      <>
        <svg width={width} height={h} role="img" aria-label={parts.map((p) => `${p.label} ${p.v}`).join(", ")}>
          {parts.map((p, i) => {
            const [a, b] = [starts[i], starts[i] + p.v / total];
            const [x1, y1] = pt(a, R);
            const [x2, y2] = pt(b, R);
            const [tx, ty] = pt((a + b) / 2, R + 12);
            const text = `${p.label} : ${formatValue(p.v, s.fmt, locale)}`;
            return (
              <g key={i}>
                {parts.length === 1 ? (
                  <circle cx={cx} cy={cy} r={R} fill={SERIES[0]} />
                ) : (
                  <path
                    d={`M${cx},${cy}L${x1},${y1}A${R},${R} 0 ${b - a > 0.5 ? 1 : 0} 1 ${x2},${y2}Z`}
                    fill={SERIES[i]}
                    stroke="#fff"
                    strokeWidth={2}
                  >
                    <title>{text}</title>
                  </path>
                )}
                {b - a > 0.04 && (
                  <text x={tx} y={ty + 4} fontSize={11} fill={INK} textAnchor={tx < cx ? "end" : "start"}>
                    {Math.round((b - a) * 100)} %
                  </text>
                )}
              </g>
            );
          })}
          {type === "donut" && (
            <>
              <circle cx={cx} cy={cy} r={R * 0.55} fill="#fff" />
              <text x={cx} y={cy + 5} fontSize={14} fontWeight={600} fill={INK} textAnchor="middle">
                {formatValue(Number(total.toPrecision(12)), s.fmt, locale)}
              </text>
            </>
          )}
        </svg>
        {legend(parts.map((p) => p.label))}
      </>
    );
  }

  const many = series.length > 1;
  if (type === "scatter" || type === "hbar") {
    const h2 = height - (many ? 22 : 0);
    const nums = series.flatMap((q) => q.values.filter((v) => v !== null));
    const names = legend(series.map((q) => q.name));
    const tip = (label: string, q: ChartData["series"][number], v: number) =>
      `${label ? `${label} – ` : ""}${q.name} : ${formatValue(v, q.fmt, locale)}`;
    if (type === "hbar") {
      const scale = ticks(Math.min(0, ...nums), Math.max(0, ...nums));
      const [a, z] = [scale[0], scale[scale.length - 1]];
      const start = 14 + Math.min(110, Math.max(...labels.map((l) => l.length)) * 6.3);
      const X = (v: number) => start + ((v - a) / (z - a || 1)) * (width - start - 18);
      const row = (h2 - 30) / labels.length;
      const thick = Math.min(24, (row * 0.76) / series.length - 1);
      const skip = Math.max(1, Math.ceil(13 / row));
      return (
        <div>
          <svg width={width} height={h2} role="img" aria-label={series.map((q) => q.name).join(", ")}>
            {scale.map((m) => (
              <g key={m}>
                <line x1={X(m)} x2={X(m)} y1={6} y2={h2 - 22} stroke={m === 0 ? SOFT : GRID} />
                <text x={X(m)} y={h2 - 8} fontSize={10.5} fill={SOFT} textAnchor="middle">
                  {short(m)}
                </text>
              </g>
            ))}
            {labels.map((l, i) => {
              const mid = 8 + row * (i + 0.5);
              return (
                <g key={i}>
                  {i % skip === 0 && (
                    <text x={start - 6} y={mid + 3.5} fontSize={10.5} fill={INK} textAnchor="end">
                      {l.length > 17 ? `${l.slice(0, 16)}…` : l}
                    </text>
                  )}
                  {thick > 0 &&
                    series.map((q, k) => {
                      const v = q.values[i];
                      if (v === null) return null;
                      const top = mid - ((thick + 1) * series.length) / 2 + k * (thick + 1);
                      return (
                        <rect
                          key={k}
                          x={Math.min(X(0), X(v))}
                          y={top}
                          width={Math.abs(X(v) - X(0))}
                          height={thick}
                          rx={Math.min(3, thick / 2)}
                          fill={SERIES[k]}
                        >
                          <title>{tip(l, q, v)}</title>
                        </rect>
                      );
                    })}
                </g>
              );
            })}
          </svg>
          {many && names}
        </div>
      );
    }
    const xs = data.xs ?? labels.map((_, i) => i + 1);
    const known = xs.filter((v) => v !== null);
    const [tx, ty] = [
      ticks(Math.min(...known, Infinity), Math.max(...known, -Infinity)),
      ticks(Math.min(...nums), Math.max(...nums)),
    ];
    const start = 12 + Math.max(...ty.map((m) => short(m).length)) * 6.2;
    const X = (v: number) => start + 8 + ((v - tx[0]) / (tx[tx.length - 1] - tx[0] || 1)) * (width - start - 28);
    const Y = (v: number) => h2 - 24 - ((v - ty[0]) / (ty[ty.length - 1] - ty[0] || 1)) * (h2 - 38);
    if (!known.length) return null;
    return (
      <div>
        <svg width={width} height={h2} role="img" aria-label={series.map((q) => q.name).join(", ")}>
          {ty.map((m) => (
            <g key={`y${m}`}>
              <line x1={start} x2={width - 12} y1={Y(m)} y2={Y(m)} stroke={GRID} />
              <text x={start - 5} y={Y(m) + 3.5} fontSize={10.5} fill={SOFT} textAnchor="end">
                {short(m)}
              </text>
            </g>
          ))}
          {tx.map((m) => (
            <text key={`x${m}`} x={X(m)} y={h2 - 8} fontSize={10.5} fill={SOFT} textAnchor="middle">
              {short(m)}
            </text>
          ))}
          {series.map((q, k) =>
            q.values.map((v, i) =>
              v === null || xs[i] === null ? null : (
                <circle
                  key={`${k}-${i}`}
                  cx={X(xs[i])}
                  cy={Y(v)}
                  r={4.5}
                  fill={SERIES[k]}
                  stroke="#fff"
                  strokeWidth={1.5}
                >
                  <title>{`${xs[i].toLocaleString(locale)} ; ${tip("", q, v)}`}</title>
                </circle>
              ),
            ),
          )}
        </svg>
        {many && names}
      </div>
    );
  }
  const stacked = type === "stack";
  const h = height - (many ? 22 : 0);
  // Stacked bars: the positive values go up from zero, the negative ones go down.
  const under = (k: number, i: number, sign: number) =>
    series.slice(0, k).reduce((t, q) => t + (Math.sign(q.values[i] ?? 0) === sign ? q.values[i]! : 0), 0);
  const all = stacked
    ? labels.flatMap((_, i) => [under(series.length, i, 1), under(series.length, i, -1)])
    : series.flatMap((s) => s.values.filter((v) => v !== null));
  const zero = type !== "line";
  const marks = ticks(Math.min(zero ? 0 : Infinity, ...all), Math.max(zero ? 0 : -Infinity, ...all));
  const [lo, hi] = [marks[0], marks[marks.length - 1]];
  const left = 12 + Math.max(...marks.map((m) => short(m).length)) * 6.2;
  const [top, bottom] = [10, h - 24];
  const y = (v: number) => bottom - ((v - lo) / (hi - lo || 1)) * (bottom - top);
  const band = (width - left - 12) / labels.length;
  const x = (i: number) => left + band * (i + 0.5);
  const every = Math.max(1, Math.ceil((Math.max(...labels.map((l) => Math.min(l.length, 14))) * 6.4) / band));
  const barW = Math.min(28, (band * 0.76) / (stacked ? 1 : series.length) - 2);
  const base = y(Math.max(lo, Math.min(0, hi)));
  return (
    <div className="relative" onPointerLeave={() => setOver(null)}>
      <svg
        width={width}
        height={h}
        role="img"
        aria-label={series.map((s) => s.name).join(", ")}
        onPointerMove={(e) => {
          const i = Math.floor((e.clientX - e.currentTarget.getBoundingClientRect().left - left) / band);
          setOver(i >= 0 && i < labels.length ? i : null);
        }}
      >
        {marks.map((m) => (
          <g key={m}>
            <line x1={left} x2={width - 12} y1={y(m)} y2={y(m)} stroke={m === 0 ? SOFT : GRID} strokeWidth={1} />
            <text x={left - 5} y={y(m) + 3.5} fontSize={10.5} fill={SOFT} textAnchor="end">
              {short(m)}
            </text>
          </g>
        ))}
        {labels.map(
          (l, i) =>
            i % every === 0 && (
              <text key={i} x={x(i)} y={h - 8} fontSize={10.5} fill={SOFT} textAnchor="middle">
                {l.length > 14 ? `${l.slice(0, 13)}…` : l}
              </text>
            ),
        )}
        {over !== null &&
          (type === "bar" || stacked ? (
            <rect x={x(over) - band / 2} y={top} width={band} height={bottom - top} fill={INK} opacity={0.05} />
          ) : (
            <line x1={x(over)} x2={x(over)} y1={top} y2={bottom} stroke={SOFT} strokeDasharray="3 3" />
          ))}
        {series.map((s, k) => {
          const color = SERIES[k];
          if (stacked)
            return s.values.map((v, i) => {
              if (!v || barW <= 0) return null;
              const from = under(k, i, Math.sign(v));
              const [p, q] = [y(from), y(from + v)];
              return (
                <rect
                  key={`${k}-${i}`}
                  x={x(i) - barW / 2}
                  y={Math.min(p, q)}
                  width={barW}
                  height={Math.max(0.5, Math.abs(p - q) - 1)}
                  fill={color}
                />
              );
            });
          if (type === "bar")
            return s.values.map((v, i) => {
              if (v === null || barW <= 0) return null;
              const [a, b] = [y(v), base];
              const up = v >= 0;
              const X = x(i) - ((barW + 2) * series.length - 2) / 2 + k * (barW + 2);
              const H = Math.abs(a - b);
              const r = Math.min(4, barW / 2, H);
              const q = up ? 1 : -1;
              return (
                <path
                  key={`${k}-${i}`}
                  fill={color}
                  d={`M${X},${b}V${a + q * r}Q${X},${a} ${X + r},${a}H${X + barW - r}Q${X + barW},${a} ${X + barW},${a + q * r}V${b}Z`}
                />
              );
            });
          // A missing value cuts the line instead of being drawn as a zero.
          const runs: number[][] = [];
          s.values.forEach((v, i) => {
            if (v === null) return;
            if (i && s.values[i - 1] !== null) runs[runs.length - 1].push(i);
            else runs.push([i]);
          });
          const path = (run: number[]) => run.map((i, n) => `${n ? "L" : "M"}${x(i)},${y(s.values[i]!)}`).join("");
          return (
            <g key={k}>
              {type === "area" &&
                runs.map((run, n) => (
                  <path
                    key={n}
                    d={`${path(run)}L${x(run[run.length - 1])},${base}L${x(run[0])},${base}Z`}
                    fill={color}
                    opacity={0.16}
                  />
                ))}
              {runs.map((run, n) => (
                <path key={n} d={path(run)} fill="none" stroke={color} strokeWidth={2} strokeLinejoin="round" />
              ))}
              {s.values.map(
                (v, i) =>
                  v !== null &&
                  (labels.length <= 24 || i === over) && (
                    <circle key={i} cx={x(i)} cy={y(v)} r={4} fill={color} stroke="#fff" strokeWidth={2} />
                  ),
              )}
            </g>
          );
        })}
      </svg>
      {over !== null && (
        <div
          className="pointer-events-none absolute z-10 rounded-md border bg-white px-2 py-1 text-[11px] whitespace-nowrap shadow-md"
          style={{
            top: 6,
            color: INK,
            borderColor: GRID,
            ...(x(over) > width / 2 ? { right: width - x(over) + 10 } : { left: x(over) + 10 }),
          }}
        >
          <strong>{labels[over]}</strong>
          {series.map((s, k) => (
            <div key={k} className="flex items-center gap-1.5 tabular-nums">
              <span aria-hidden className="size-2 rounded-sm" style={{ background: SERIES[k] }} />
              {many && `${s.name} : `}
              {s.values[over] === null ? "–" : formatValue(s.values[over], s.fmt, locale)}
            </div>
          ))}
        </div>
      )}
      {many && legend(series.map((s) => s.name))}
    </div>
  );
}

/** A chart placed on the sheet: moved by its title bar, resized by its corner. */
export function ChartBox({
  book,
  sheet,
  chart,
  canEdit,
  locale,
  w,
  zoom = 1,
}: {
  zoom?: number;
  book: Workbook;
  sheet: Sheet;
  chart: Chart;
  canEdit: boolean;
  locale: string;
  w: Words;
}) {
  const [live, setLive] = useState<Partial<Chart>>({});
  const c = { ...chart, ...live };
  const data = chartData(book, sheet, chart, locale, w);
  const set = (patch: Partial<Chart>) => book.setChart(sheet, { ...chart, ...patch });
  const drag = (make: (dx: number, dy: number) => Partial<Chart>) => ({
    onPointerDown: (e: React.PointerEvent<HTMLElement>) => {
      e.stopPropagation();
      if (!canEdit) return;
      const el = e.currentTarget;
      const [x0, y0] = [e.clientX, e.clientY];
      let patch: Partial<Chart> = {};
      el.setPointerCapture(e.pointerId);
      el.onpointermove = (m) => setLive((patch = make((m.clientX - x0) / zoom, (m.clientY - y0) / zoom)));
      el.onpointerup = el.onpointercancel = () => {
        el.onpointermove = el.onpointerup = el.onpointercancel = null;
        if (Object.keys(patch).length) set(patch);
        setLive({});
      };
    },
  });
  const field = "input h-8 w-full";
  return (
    <figure
      className="absolute flex flex-col overflow-hidden rounded-md border border-[#d5dbe4] bg-white text-[#17202e] shadow-sm"
      style={{ left: c.x, top: c.y, width: c.w, height: c.h }}
      onPointerDown={(e) => e.stopPropagation()}
    >
      <figcaption
        className={`flex h-8 shrink-0 touch-none items-center gap-1 ps-2 text-sm font-semibold ${canEdit ? "cursor-move" : ""}`}
        {...drag((dx, dy) => ({ x: Math.max(48, chart.x + dx), y: Math.max(24, chart.y + dy) }))}
      >
        <span className="me-auto truncate">{chart.title}</span>
        {canEdit && (
          <span className="flex" onPointerDown={(e) => e.stopPropagation()}>
            <Menu icon={Settings2} label={w.chartSetup}>
              {(close) => (
                <div className="grid gap-2 p-1.5 font-normal text-fg">
                  <label className="grid gap-1 text-xs">
                    {w.chartTitle}
                    <input
                      className={field}
                      value={chart.title}
                      maxLength={120}
                      onChange={(e) => set({ title: e.target.value })}
                    />
                  </label>
                  <label className="grid gap-1 text-xs">
                    {w.chartType}
                    <select
                      className={field}
                      value={chart.type}
                      onChange={(e) => set({ type: e.target.value as Chart["type"] })}
                    >
                      {chartTypes(locale).map(([k, label]) => (
                        <option key={k} value={k}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="grid gap-1 text-xs">
                    {w.chartRange}
                    <input
                      key={chart.range}
                      className={field}
                      defaultValue={chart.range}
                      onBlur={(e) => {
                        const x = parseRange(e.target.value);
                        if (x) set({ range: rangeName(x) });
                        else e.target.value = chart.range;
                      }}
                      onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
                    />
                  </label>
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={() => {
                      close();
                      book.setChart(sheet, chart.id);
                    }}
                  >
                    <Trash2 className="size-4" aria-hidden />
                    {w.chartRemove}
                  </button>
                </div>
              )}
            </Menu>
          </span>
        )}
      </figcaption>
      {data.series.length ? (
        <ChartView type={chart.type} data={data} width={c.w - 2} height={c.h - 38} locale={locale} other={w.other} />
      ) : (
        <p className="m-auto p-4 text-center text-sm text-[#5b6678]">{fill(w.chartEmpty, { n: chart.range })}</p>
      )}
      {canEdit && (
        <span
          aria-hidden
          title={w.chartResize}
          className="absolute end-0 bottom-0 cursor-nwse-resize touch-none p-0.5 text-[#8a94a6]"
          {...drag((dx, dy) => ({ w: Math.max(220, chart.w + dx), h: Math.max(160, chart.h + dy) }))}
        >
          <GripHorizontal className="size-3.5 -rotate-45" />
        </span>
      )}
    </figure>
  );
}
