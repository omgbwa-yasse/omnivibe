import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { report } from "@/lib/attendance";
import { currentEntity } from "@/lib/entity";

import { ReportView } from "../../hr/hr-tabs";
import { AttendanceTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("attendance.tabs.reports") };
}

const REPORTS = [
  "today",
  "absenteeism",
  "lateness",
  "balances",
  "liability",
  "by_type",
  "overtime",
  "closing",
  "approval_delay",
] as const;

type Search = { name?: string; from?: string; to?: string };

/** R01–R10 — reports, with the CSV export of the days (F20). */
export default async function ReportsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const name = REPORTS.find((r) => r === sp.name) ?? "today";
  let data;
  try {
    data = await report(name, { entity: entity.id, from: sp.from, to: sp.to });
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("attendance.title"), href: "/attendance" }, { label: t("attendance.tabs.reports") }]}
      >
        <form className="flex flex-wrap items-end gap-2 text-sm">
          <select name="name" defaultValue={name} className="input h-8" aria-label={t("attendance.report")}>
            {REPORTS.map((r) => (
              <option key={r} value={r}>
                {t(`attendance.reports.${r}`)}
              </option>
            ))}
          </select>
          <input
            type="date"
            name="from"
            defaultValue={sp.from}
            className="input h-8"
            aria-label={t("attendance.from")}
          />
          <input type="date" name="to" defaultValue={sp.to} className="input h-8" aria-label={t("attendance.to")} />
          <button className="btn-secondary h-8">{t("attendance.show")}</button>
        </form>
        <a
          className="btn-secondary h-8"
          href={`/attendance/file?path=attendance%2Fexport&entity=${entity.id}&from=${sp.from ?? ""}&to=${sp.to ?? ""}`}
        >
          CSV
        </a>
        <a
          className="btn-secondary h-8"
          href={`${`/attendance/file?path=attendance%2Fexport&entity=${entity.id}&from=${sp.from ?? ""}&to=${sp.to ?? ""}`}&as=ics`}
        >
          iCalendar
        </a>
      </ControlPanel>
      <AttendanceTabs current="/attendance/reports" />
      <div className="p-4">
        <section className="card p-4">
          <h2 className="mb-2 text-lg font-semibold">{t(`attendance.reports.${name}`)}</h2>
          <ReportView data={data} />
        </section>
      </div>
    </>
  );
}
