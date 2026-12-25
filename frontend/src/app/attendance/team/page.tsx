import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { team } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";

import { AttendanceTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.tabs.team") };
}

const iso = (d: Date) => d.toISOString().slice(0, 10);

/** F19 — team calendar of a month; confidential types shown as « Absent ». */
export default async function TeamPage({ searchParams }: { searchParams: Promise<{ month?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const [y, m] = (sp.month ?? new Date().toISOString().slice(0, 7)).split("-").map(Number);
  const first = new Date(Date.UTC(y, m - 1, 1));
  const last = new Date(Date.UTC(y, m, 0));
  let data;
  try {
    data = await team(entity.id, iso(first), iso(last));
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const days = Array.from({ length: last.getUTCDate() }, (_, i) => iso(new Date(Date.UTC(y, m - 1, i + 1))));
  const shift = (n: number) => iso(new Date(Date.UTC(y, m - 1 + n, 1))).slice(0, 7);
  const cell = (emp: string, day: string) =>
    data.absences.find((a) => a.employee_id === emp && a.starts_on <= day && a.ends_on >= day);
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("attendance.title"), href: "/attendance" }, { label: t("attendance.tabs.team") }]}
      >
        <nav className="flex items-center gap-2 text-sm">
          <a className="btn-secondary" href={`?month=${shift(-1)}`}>
            ←
          </a>
          <span className="font-medium">
            {first.toLocaleDateString(intl, { month: "long", year: "numeric", timeZone: "UTC" })}
          </span>
          <a className="btn-secondary" href={`?month=${shift(1)}`}>
            →
          </a>
        </nav>
      </ControlPanel>
      <AttendanceTabs current="/attendance/team" />
      <div className="p-4">
        <div className="card overflow-x-auto p-2">
          <table className="text-xs">
            <thead>
              <tr>
                <th className="sticky start-0 bg-surface p-1 text-left">{t("attendance.employee")}</th>
                {days.map((d) => (
                  <th
                    key={d}
                    className={`w-6 p-0.5 text-center ${data.conflicts.includes(d) ? "text-danger-text" : "text-muted"}`}
                  >
                    {Number(d.slice(8))}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.employees.map((e) => (
                <tr key={e.id}>
                  <th className="sticky start-0 whitespace-nowrap bg-surface p-1 text-left font-medium">{e.name}</th>
                  {days.map((d) => {
                    const a = cell(e.id, d);
                    return (
                      <td
                        key={d}
                        title={a ? a.name || t("attendance.absent") : undefined}
                        className="h-5 border border-line"
                        style={a ? { background: a.color, opacity: a.status === "approved" ? 1 : 0.45 } : undefined}
                      />
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
          {data.conflicts.length > 0 && <p className="mt-2 text-sm text-danger-text">{t("attendance.conflicts")}</p>}
        </div>
      </div>
    </>
  );
}
