import type { Metadata } from "next";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { importJobs, importers, type ImportJobRow, type ImporterRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { UploadForm } from "./upload-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("imports.title") };
}

/** Module 123 — import assistant (step 1) and the imports already done. */
export default async function ImportsPage() {
  const { t, intl } = await getT();
  let entityId: number;
  let types: ImporterRow[];
  let jobs: ImportJobRow[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [types, jobs] = await Promise.all([importers(entity.id), importJobs(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "medium", timeStyle: "short" });
  const label = (code: string) => types.find((x) => x.code === code)?.label ?? code;

  return (
    <>
      <ControlPanel crumbs={[{ label: t("imports.title") }]} />
      <div className="grid gap-6 p-4 lg:grid-cols-[1fr_1.2fr]">
        <section className="card p-4" aria-labelledby="imp-new">
          <h2 id="imp-new" className="mb-3 text-lg font-semibold">
            {t("imports.new")}
          </h2>
          {types.length === 0 ? (
            <EmptyState title={t("imports.noRight")} />
          ) : (
            <UploadForm entityId={entityId} importers={types} />
          )}
        </section>
        <section className="card p-4" aria-labelledby="imp-history">
          <h2 id="imp-history" className="mb-3 text-lg font-semibold">
            {t("imports.history")}
          </h2>
          {jobs.length === 0 ? (
            <EmptyState title={t("imports.noHistory")} />
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-start text-muted">
                  <th className="py-1 text-start font-medium">{t("imports.col.when")}</th>
                  <th className="py-1 text-start font-medium">{t("imports.col.what")}</th>
                  <th className="py-1 text-end font-medium">{t("imports.col.created")}</th>
                  <th className="py-1 text-end font-medium">{t("imports.col.failed")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {jobs.map((j) => (
                  <tr key={j.id}>
                    <td className="py-1.5">
                      {when.format(new Date(j.finished_at ?? j.created_at))}
                      <span className="block text-muted">{j.created_by}</span>
                    </td>
                    <td className="py-1.5">
                      {label(j.importer)}
                      <span className="block text-muted">{j.file_name}</span>
                    </td>
                    <td className="py-1.5 text-end">{j.created}</td>
                    <td className="py-1.5 text-end">{j.failed}</td>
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
