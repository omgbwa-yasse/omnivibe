import Link from "next/link";
import { ChevronLeft, ChevronRight } from "lucide-react";

import type { FieldMeta, Row } from "@/lib/apps";

/** Date field a calendar is laid out on ( 's date_start): only screens that plan something get a calendar
 *  (appointments, bookings, sessions, trips…), never a birth date or a validity end. */
const PLANNED =
  /schedul|^start|appointment|planned|booked|slot|visit|meeting|session|departure|pickup|^date$|expected|promised|due_date|^(starts|begins)/;
const NOT_PLANNED = /birth|valid|expir|created|updated|archived|closed|signed|paid|issued/;

export function calendarField(fields: FieldMeta[], chosen?: string | null): FieldMeta | undefined {
  if (chosen) return fields.find((f) => f.name === chosen);
  return fields.find(
    (f) => (f.type === "date" || f.type === "datetime") && PLANNED.test(f.name) && !NOT_PLANNED.test(f.name),
  );
}

/** First and last day of a `YYYY-MM` month (today's month when invalid). */
export function monthBounds(month: string | undefined): { month: string; from: string; to: string } {
  const now = new Date();
  const m = /^(\d{4})-(\d{2})$/.exec(month ?? "");
  const y = m ? Number(m[1]) : now.getFullYear();
  const mo = m ? Number(m[2]) - 1 : now.getMonth();
  const pad = (n: number) => String(n).padStart(2, "0");
  const last = new Date(Date.UTC(y, mo + 1, 0)).getUTCDate();
  return { month: `${y}-${pad(mo + 1)}`, from: `${y}-${pad(mo + 1)}-01`, to: `${y}-${pad(mo + 1)}-${pad(last)}` };
}

function shift(month: string, by: number): string {
  const [y, m] = month.split("-").map(Number);
  const d = new Date(Date.UTC(y, m - 1 + by, 1));
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}`;
}

/** Month grid of the records on their date (  calendar view), each a link to its sheet. */
export function CalendarView({
  rows,
  field,
  month,
  base,
  href,
  locale,
}: {
  rows: Row[];
  field: FieldMeta;
  month: string;
  base: string;
  href: (month: string) => string;
  locale: string;
}) {
  const intl = locale === "en" ? "en-GB" : "fr-FR";
  const [y, m] = month.split("-").map(Number);
  const first = new Date(Date.UTC(y, m - 1, 1));
  const days = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const lead = (first.getUTCDay() + 6) % 7; // weeks start on Monday
  const byDay = new Map<number, Row[]>();
  for (const r of rows) {
    const v = String(r[field.name] ?? "");
    if (!v.startsWith(month)) continue;
    const d = Number(v.slice(8, 10));
    byDay.set(d, [...(byDay.get(d) ?? []), r]);
  }
  const weekdays = Array.from({ length: 7 }, (_, i) =>
    new Date(Date.UTC(2024, 0, 1 + i)).toLocaleDateString(intl, { weekday: "short", timeZone: "UTC" }),
  );
  const today = new Date().toISOString().slice(0, 10);
  const cells = [...Array(lead).fill(null), ...Array.from({ length: days }, (_, i) => i + 1)];
  while (cells.length % 7) cells.push(null);
  return (
    <section className="card p-3" aria-label={field.label}>
      <div className="mb-3 flex items-center gap-2">
        <Link href={href(shift(month, -1))} className="btn-secondary px-2" aria-label="←">
          <ChevronLeft className="size-4" aria-hidden />
        </Link>
        <Link href={href(shift(month, 1))} className="btn-secondary px-2" aria-label="→">
          <ChevronRight className="size-4" aria-hidden />
        </Link>
        <h2 className="font-semibold first-letter:uppercase">
          {first.toLocaleDateString(intl, { month: "long", year: "numeric", timeZone: "UTC" })}
        </h2>
        <span className="text-sm text-muted">· {field.label}</span>
      </div>
      <div className="grid grid-cols-7 gap-px overflow-hidden rounded-md border border-line bg-line text-sm">
        {weekdays.map((w) => (
          <div key={w} className="bg-subtle p-1 text-center text-xs font-medium text-muted">
            {w}
          </div>
        ))}
        {cells.map((d, i) => {
          const iso = d ? `${month}-${String(d).padStart(2, "0")}` : "";
          return (
            <div key={i} className={`min-h-24 bg-surface p-1 ${d ? "" : "bg-subtle/50"}`}>
              {d && (
                <>
                  <div className={`mb-1 text-xs ${iso === today ? "font-bold text-brand" : "text-muted"}`}>{d}</div>
                  <ul className="flex flex-col gap-0.5">
                    {(byDay.get(d) ?? []).map((r) => {
                      const v = String(r[field.name] ?? "");
                      const time = field.type === "datetime" && v.length > 10 ? v.slice(11, 16) : "";
                      return (
                        <li key={r.id}>
                          <Link
                            href={`${base}/${r.id}`}
                            className="block truncate rounded bg-brand-subtle px-1 py-0.5 text-xs text-brand hover:bg-brand hover:text-white"
                            title={String(r._label ?? r.id)}
                          >
                            {time && <span className="me-1 tabular-nums">{time}</span>}
                            {r._label ?? `#${r.id}`}
                          </Link>
                        </li>
                      );
                    })}
                  </ul>
                </>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
