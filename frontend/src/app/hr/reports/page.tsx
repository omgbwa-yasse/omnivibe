import type { Metadata } from "next";
import Link from "next/link";
import { Download } from "lucide-react";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { hrFile, hrRegister, hrReport } from "@/lib/hr";
import { formatDate } from "@/lib/labels";

import { freezeRegister } from "../actions";
import { HrTabs, ReportView } from "../hr-tabs";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("hr.tabs.reports") };
}

const REPORTS = [
  "headcount",
  "flows",
  "turnover",
  "pyramid",
  "breakdown",
  "deadlines",
  "completeness",
  "vacancies",
  "dsmo",
  "register",
] as const;
type Search = { r?: string; start?: string; end?: string; date?: string; year?: string };

/** R01–R10 — reports, staff register (F17) and exports (F18). */
export default async function ReportsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  const name = (REPORTS as readonly string[]).includes(sp.r ?? "") ? sp.r! : "headcount";
  let data: unknown;
  try {
    data =
      name === "register"
        ? await hrRegister(entity.id)
        : await hrReport(entity.id, name, { start: sp.start, end: sp.end, date: sp.date, year: sp.year });
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const register = name === "register" ? (data as Awaited<ReturnType<typeof hrRegister>>) : null;
  const periodic = name === "flows" || name === "turnover";

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("hr.title"), href: "/hr" }, { label: t("hr.tabs.reports") }]}
        actions={
          <>
            <a href={hrFile("hr/export", { entity: entity.id, format: "csv" })} className="btn-secondary">
              <Download className="size-4" aria-hidden /> CSV
            </a>
            <a href={hrFile("hr/export", { entity: entity.id, format: "json" })} className="btn-secondary">
              <Download className="size-4" aria-hidden /> HR Open
            </a>
          </>
        }
      />
      <HrTabs current="/hr/reports" />
      <div className="flex flex-col gap-4 p-4">
        <nav aria-label={t("hr.tabs.reports")} className="flex flex-wrap gap-1">
          {REPORTS.map((r) => (
            <Link
              key={r}
              href={`/hr/reports?r=${r}`}
              aria-current={name === r ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${name === r ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
            >
              {t(`hr.reports.${r}`)}
            </Link>
          ))}
        </nav>

        {name !== "register" && (
          <form className="flex flex-wrap items-end gap-3">
            <input type="hidden" name="r" value={name} />
            {periodic ? (
              <>
                <Field name="start" type="date" label={t("hr.fields.startsOn")} defaultValue={sp.start} />
                <Field name="end" type="date" label={t("hr.fields.endsOn")} defaultValue={sp.end} />
              </>
            ) : name === "dsmo" ? (
              <Field name="year" type="number" label={t("hr.fields.year")} defaultValue={sp.year} />
            ) : (
              <Field name="date" type="date" label={t("hr.fields.date")} defaultValue={sp.date} />
            )}
            <ConfirmButton className="btn-secondary">{t("hr.apply")}</ConfirmButton>
          </form>
        )}

        <section aria-label={t(`hr.reports.${name}`)} className="card p-4">
          {register ? (
            <>
              <SubmitForm action={freezeRegister} label={t("hr.freeze")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
              </SubmitForm>
              <ul className="my-3 text-sm">
                {register.snapshots.map((s) => (
                  <li key={s.id} className="flex items-center gap-2">
                    {formatDate(s.as_of, intl)} <code className="text-xs">{s.digest.slice(0, 16)}…</code>
                    <Badge tone={s.valid ? "success" : "danger"}>{t(s.valid ? "hr.intact" : "hr.altered")}</Badge>
                  </li>
                ))}
              </ul>
              <ReportView data={register.rows} />
            </>
          ) : (
            <ReportView data={data} />
          )}
        </section>
      </div>
    </>
  );
}
