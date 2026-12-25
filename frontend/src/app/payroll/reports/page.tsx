import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { periods, report } from "@/lib/payroll";

import { ReportView } from "../../hr/hr-tabs";
import { PayrollTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("payroll.tabs.reports") };
}

const REPORTS = ["ledger", "journal", "cost", "contributions", "gaps", "ytd", "anomalies"] as const;
type Search = { name?: string; period?: string };

/** R01–R08 — ledger, journal, cost, contributions per agency, gaps, year to date, anomalies (CSV export). */
export default async function ReportsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const name = REPORTS.find((r) => r === sp.name) ?? "ledger";
  let list, data;
  try {
    list = await periods(entity.id);
    const p = list.find((x) => x.id === sp.period) ?? list[0];
    data = p ? await report(p.id, name) : null;
    sp.period = p?.id;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const rows = name === "ledger" && data ? (data as { rows: unknown[] }).rows : data;
  const csv = sp.period
    ? `/payroll/file?path=${encodeURIComponent(`payroll/periods/${sp.period}/reports/${name}`)}&as=csv`
    : "";
  return (
    <>
      <ControlPanel crumbs={[{ label: t("payroll.title"), href: "/payroll" }, { label: t("payroll.tabs.reports") }]}>
        <form className="flex flex-wrap items-end gap-2 text-sm">
          <select name="name" defaultValue={name} className="input h-8" aria-label={t("payroll.report")}>
            {REPORTS.map((r) => (
              <option key={r} value={r}>
                {t(`payroll.reports.${r}`)}
              </option>
            ))}
          </select>
          <select name="period" defaultValue={sp.period} className="input h-8" aria-label={t("payroll.month")}>
            {list.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
          <button className="btn-secondary h-8">{t("payroll.show")}</button>
        </form>
        {csv && (
          <a className="btn-secondary h-8" href={csv}>
            CSV
          </a>
        )}
      </ControlPanel>
      <PayrollTabs current="/payroll/reports" />
      <div className="p-4">
        {data === null ? (
          <EmptyState title={t("payroll.noPeriod")} />
        ) : (
          <section className="card overflow-x-auto p-4">
            <h2 className="mb-2 text-lg font-semibold">{t(`payroll.reports.${name}`)}</h2>
            <ReportView data={rows} />
          </section>
        )}
      </div>
    </>
  );
}
