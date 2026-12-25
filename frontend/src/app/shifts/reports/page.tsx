import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { report } from "@/lib/shifts";

import { ReportView } from "../../hr/hr-tabs";
import { ShiftsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("shifts.tabs.reports") };
}

const REPORTS = ["summary", "coverage", "hours"] as const;
type Search = { name?: string; from?: string; to?: string; unit?: string };

/** F13 — R01 coverage, R02–R05 hours (work, on-call, night, planned overtime), summary. */
export default async function ReportsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const name = REPORTS.find((r) => r === sp.name) ?? "summary";
  let data;
  try {
    data = await report(name, { entity: entity.id, from: sp.from, to: sp.to, unit: sp.unit });
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("shifts.title"), href: "/shifts" }, { label: t("shifts.tabs.reports") }]}>
        <form className="flex flex-wrap items-end gap-2 text-sm">
          <select name="name" defaultValue={name} className="input h-8" aria-label={t("shifts.report")}>
            {REPORTS.map((r) => (
              <option key={r} value={r}>
                {t(`shifts.reports.${r}`)}
              </option>
            ))}
          </select>
          <input type="date" name="from" defaultValue={sp.from} className="input h-8" aria-label={t("shifts.from")} />
          <input type="date" name="to" defaultValue={sp.to} className="input h-8" aria-label={t("shifts.to")} />
          <button className="btn-secondary h-8">{t("shifts.show")}</button>
        </form>
      </ControlPanel>
      <ShiftsTabs current="/shifts/reports" />
      <div className="p-4">
        <section className="card p-4">
          <h2 className="mb-2 text-lg font-semibold">{t(`shifts.reports.${name}`)}</h2>
          <p className="mb-2 text-xs text-muted">{t("shifts.reportHint")}</p>
          <ReportView data={data} />
        </section>
      </div>
    </>
  );
}
