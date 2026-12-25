import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import {
  RISK_TONE,
  auditRefs,
  coverageReport,
  planReport,
  type AuditRefs,
  type CoverageReport,
  type PlanReport,
} from "@/lib/internal-audit";
import { formatDate } from "@/lib/labels";

import { AuditForm } from "../forms";
import { AuditTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.tabs.plan") };
}

/** F02 — annual plans and their approval; R01 progress and R04 coverage of the audit universe. */
export default async function PlanPage({ searchParams }: { searchParams: Promise<{ year?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const year = Number(sp.year) || new Date().getFullYear();
  let refs: AuditRefs;
  let entityId = 0;
  let progress: PlanReport | null = null;
  let coverage: CoverageReport | null = null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await auditRefs(entity.id);
    if (refs.rights.report)
      [progress, coverage] = await Promise.all([planReport(entity.id, year), coverageReport(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("internalAudit.title"), href: "/internal-audit" }, { label: t("internalAudit.tabs.plan") }]}
      />
      <AuditTabs current="plan" plan manage={r.manage} />
      <div className="px-4 pt-4">
        {r.manage && (
          <div className="flex flex-wrap items-center gap-3">
            <AuditForm path="plans" label={t("internalAudit.newPlan")} primary>
              <input type="hidden" name="entity_id" value={entityId} />
              <Field name="year" type="number" required label={t("internalAudit.form.year")} defaultValue={year + 1} />
              <Field name="title" label={t("internalAudit.form.title")} />
            </AuditForm>
            <p className="mt-3 text-sm text-muted">{t("internalAudit.planHelp")}</p>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-4">
          <section className="card">
            <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.plans")}</h2>
            {refs.plans.length === 0 ? (
              <EmptyState title={t("internalAudit.noPlan")} />
            ) : (
              <ul className="divide-y divide-line">
                {refs.plans.map((p) => (
                  <li key={p.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                    <div className="min-w-0 flex-1">
                      <Link
                        href={`/internal-audit/plan?year=${p.year}`}
                        className="font-medium text-brand hover:underline"
                      >
                        {p.year}
                        {p.title && ` · ${p.title}`}
                      </Link>
                      <p className="text-sm text-muted">
                        {t("internalAudit.planAudits", { count: p.audits })}
                        {p.approved_by &&
                          ` · ${t("internalAudit.approvedBy", { name: p.approved_by, date: formatDate(p.approved_at, intl) })}`}
                      </p>
                    </div>
                    <Badge tone={p.status === "approved" ? "success" : "warning"}>
                      {t(`internalAudit.planStatus.${p.status}`)}
                    </Badge>
                    {r.manage && p.status === "draft" && (
                      <AuditForm path={`plans/${p.id}/approve`} label={t("internalAudit.approve")} inline />
                    )}
                  </li>
                ))}
              </ul>
            )}
          </section>

          {progress && (
            <section className="card p-4">
              <h2 className="mb-3 font-medium">{t("internalAudit.progress", { year })}</h2>
              {progress.plan === null ? (
                <p className="text-sm text-muted">{t("internalAudit.noPlanForYear")}</p>
              ) : (
                <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
                  {(
                    [
                      ["completion", `${progress.completion} %`],
                      ["planned", progress.planned],
                      ["done", progress.done],
                      ["unplanned", progress.unplanned],
                    ] as const
                  ).map(([k, v]) => (
                    <div key={k}>
                      <dt className="text-sm text-muted">{t(`internalAudit.report.${k}`)}</dt>
                      <dd className="text-xl font-semibold tabular-nums">{v}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </section>
          )}

          {coverage && (
            <section className="card">
              <h2 className="border-b border-line px-4 py-3 font-medium">
                {t("internalAudit.coverage", { overdue: coverage.overdue, total: coverage.total })}
              </h2>
              {coverage.areas.length === 0 ? (
                <EmptyState title={t("internalAudit.noArea")} />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-left text-muted">
                      <tr>
                        <th className="px-4 py-2 font-medium">{t("internalAudit.form.area")}</th>
                        <th className="px-4 py-2 font-medium">{t("internalAudit.settings.risk")}</th>
                        <th className="px-4 py-2 font-medium">{t("internalAudit.lastAudit")}</th>
                        <th className="px-4 py-2 font-medium">{t("internalAudit.nextDue")}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {coverage.areas.map((x) => (
                        <tr key={x.id}>
                          <td className="px-4 py-2">
                            {x.label}
                            {x.unit && <span className="text-muted"> · {x.unit}</span>}
                          </td>
                          <td className="px-4 py-2">
                            <Badge tone={RISK_TONE[x.risk]}>{t(`internalAudit.risk.${x.risk}`)}</Badge>
                          </td>
                          <td className="px-4 py-2">{x.last_audit_on ? formatDate(x.last_audit_on, intl) : "—"}</td>
                          <td className="px-4 py-2">
                            {x.never ? (
                              <Badge tone="danger">{t("internalAudit.never")}</Badge>
                            ) : (
                              <Badge tone={x.overdue ? "danger" : "neutral"}>{formatDate(x.next_due, intl)}</Badge>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}
        </div>
      </div>
    </>
  );
}
