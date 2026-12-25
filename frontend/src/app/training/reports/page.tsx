import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { fileUrl, me, report } from "@/lib/training";

import { TrainingTabs } from "../tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.reports") };
}

const NAMES = ["plan", "hours", "gaps", "qualifications", "costs", "satisfaction"];

/** F22 — R01–R07, exportable as CSV. */
export default async function ReportsPage({
  searchParams,
}: {
  searchParams: Promise<{ name?: string; year?: string }>;
}) {
  const sp = await searchParams;
  const name = NAMES.includes(sp.name ?? "") ? sp.name! : "hours";
  const year = sp.year ?? String(new Date().getFullYear());
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, mine;
  try {
    [data, mine] = await Promise.all([report(entity.id, name, { year }), me(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.reports") }]}
      />
      <TrainingTabs current="/training/reports" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <form className="card flex flex-wrap items-end gap-3 p-4">
          <label className="flex flex-col text-sm">
            {t("training.report")}
            <select name="name" defaultValue={name} className="input">
              {NAMES.map((n) => (
                <option key={n} value={n}>
                  {t(`training.reports.${n}`)}
                </option>
              ))}
            </select>
          </label>
          <label className="flex flex-col text-sm">
            {t("training.year")}
            <input name="year" defaultValue={year} className="input w-24" inputMode="numeric" />
          </label>
          <ConfirmButton className="btn-primary">{t("training.show")}</ConfirmButton>
          <a
            className="ml-auto text-brand underline"
            href={`${fileUrl(`training/reports/${name}`, "csv")}&entity=${entity.id}&year=${encodeURIComponent(year)}`}
          >
            CSV
          </a>
        </form>
        <section className="card overflow-x-auto p-4">
          <h2 className="mb-2 text-lg font-semibold">{t(`training.reports.${name}`)}</h2>
          {data.rows.length === 0 ? (
            <p className="text-sm text-muted">{t("training.none")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  {data.columns.map((c) => (
                    <th key={c} className="p-1.5">
                      {t(`training.cols.${c}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line tabular-nums">
                {data.rows.map((r, i) => (
                  <tr key={i}>
                    {data.columns.map((c) => (
                      <td key={c} className="p-1.5">
                        {r[c] === true ? "✓" : r[c] === false ? "" : String(r[c] ?? "")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
