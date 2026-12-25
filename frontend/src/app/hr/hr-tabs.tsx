import Link from "next/link";

import { getT } from "@/i18n/server";

const TABS = [
  ["/hr", "hr.tabs.employees"],
  ["/hr/approvals", "hr.tabs.approvals"],
  ["/hr/reports", "hr.tabs.reports"],
  ["/hr/config", "hr.tabs.config"],
] as const;

/** Second-level navigation of module 31 (§3.11). */
export async function HrTabs({ current }: { current: string }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("hr.title")} className="flex flex-wrap gap-1 px-4 pt-4">
      {TABS.map(([href, key]) => (
        <Link
          key={href}
          href={href}
          aria-current={current === href ? "page" : undefined}
          className={`rounded-md px-3 py-1 text-sm font-medium ${current === href ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
        >
          {t(key)}
        </Link>
      ))}
    </nav>
  );
}

/** Generic rendering of a report answer: arrays of objects as tables, objects as key/value lists. */
export function ReportView({ data }: { data: unknown }) {
  if (Array.isArray(data)) {
    if (data.length === 0) return <p className="text-sm text-muted">—</p>;
    if (typeof data[0] !== "object" || data[0] === null) return <p className="text-sm">{data.join(", ")}</p>;
    const cols = Object.keys(data[0] as object);
    return (
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-muted">
            <tr>
              {cols.map((c) => (
                <th key={c} className="p-1.5">
                  {humanize(c)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {data.map((row, i) => (
              <tr key={i}>
                {cols.map((c) => (
                  <td key={c} className="p-1.5 tabular-nums">
                    {format((row as Record<string, unknown>)[c])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  if (data && typeof data === "object") {
    return (
      <dl className="grid gap-x-4 gap-y-2 text-sm sm:grid-cols-[max-content_1fr]">
        {Object.entries(data).map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="font-medium text-muted">{humanize(k)}</dt>
            <dd>{v && typeof v === "object" ? <ReportView data={v} /> : format(v)}</dd>
          </div>
        ))}
      </dl>
    );
  }
  return <p className="text-sm">{format(data)}</p>;
}

function format(v: unknown): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "object") return JSON.stringify(v);
  return String(v);
}

/** Report keys come from the API in snake_case: show them as words ("hired_on" → "Hired on"). */
function humanize(key: string): string {
  const s = key.replace(/_/g, " ").trim();
  return s.charAt(0).toUpperCase() + s.slice(1);
}
