import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { fileUrl, me, report } from "@/lib/recruitment";

import { RecruitmentTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.tabs.reports") };
}

const NAMES = ["funnel", "delays", "sources", "offers", "jury", "quality"];

/** F19 — R01–R06, exportable as CSV. */
export default async function ReportsPage({
  searchParams,
}: {
  searchParams: Promise<{ name?: string; start?: string; end?: string }>;
}) {
  const sp = await searchParams;
  const name = NAMES.includes(sp.name ?? "") ? sp.name! : "funnel";
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, home;
  try {
    [data, home] = await Promise.all([report(entity.id, name, { start: sp.start, end: sp.end }), me(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("recruitment.title"), href: "/recruitment" }, { label: t("recruitment.tabs.reports") }]}
      />
      <RecruitmentTabs current="/recruitment/reports" rights={home.rights} />
      <div className="space-y-4 p-4">
        <form className="card flex flex-wrap items-end gap-3 p-3">
          <label className="flex flex-col text-sm">
            {t("recruitment.reportName")}
            <select name="name" defaultValue={name} className="input">
              {NAMES.map((n) => (
                <option key={n} value={n}>
                  {t(`recruitment.reports.${n}`)}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col text-sm">
            {t("recruitment.from")}
            <input type="date" name="start" defaultValue={sp.start ?? ""} className="input" />
          </label>
          <label className="flex flex-col text-sm">
            {t("recruitment.to")}
            <input type="date" name="end" defaultValue={sp.end ?? ""} className="input" />
          </label>
          <button className="btn btn-secondary" type="submit">
            {t("recruitment.show")}
          </button>
          <a
            className="ml-auto text-sm text-brand underline"
            href={fileUrl(`recruitment/reports/${name}`, {
              as: "csv",
              entity: entity.id,
              start: sp.start,
              end: sp.end,
            })}
          >
            CSV
          </a>
        </form>
        <p className="text-sm text-muted">{t(`recruitment.reportHelp.${name}`)}</p>
        {data.rows.length === 0 ? (
          <EmptyState title={t("recruitment.none")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  {data.columns.map((c) => (
                    <th key={c} className="p-2">
                      {t(`recruitment.columns.${c}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.rows.map((r, i) => (
                  <tr key={i}>
                    {data.columns.map((c) => (
                      <td key={c} className="p-2">
                        {String(r[c] ?? "")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
