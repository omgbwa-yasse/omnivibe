import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { lists, me, REQUISITION_TONE, requisitions } from "@/lib/recruitment";

import { requisitionAction, saveRequisition } from "../actions";
import { RecruitmentTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.tabs.requisitions") };
}

const KINDS = ["permanent", "fixed_term", "temporary", "apprenticeship", "internship"];

/** F01 — requisitions: draft, submission, HR validation, direction approval (RG01, RG02). */
export default async function RequisitionsPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const { status } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, home, l;
  try {
    [rows, home, l] = await Promise.all([requisitions(entity.id, status), me(entity.id), lists(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const r = home.rights;
  const uid = (rq: { requested_by_id: number | null }) => rq.requested_by_id;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("recruitment.title"), href: "/recruitment" },
          { label: t("recruitment.tabs.requisitions") },
        ]}
      />
      <RecruitmentTabs current="/recruitment/requisitions" rights={r} />
      <div className="space-y-4 p-4">
        {r.request && (
          <div>
            <SubmitForm
              action={saveRequisition}
              label={t("recruitment.newRequisition")}
              className="mt-3 flex flex-wrap items-end gap-3"
            >
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="job_id"
                label={t("recruitment.job")}
                required
                options={l.jobs.map((j) => ({ value: j.id, label: j.name }))}
                placeholder=""
              />
              <Select
                name="unit_id"
                label={t("recruitment.unit")}
                required
                options={l.units.map((u) => ({ value: u.id, label: u.name }))}
                placeholder=""
              />
              <Select
                name="reason_id"
                label={t("recruitment.reason")}
                required
                options={l.reasons.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.name }))}
                placeholder=""
              />
              <Field
                name="headcount"
                type="number"
                min={1}
                defaultValue={1}
                label={t("recruitment.headcount")}
                className="w-24"
              />
              <Select
                name="contract_kind"
                label={t("recruitment.contractKind")}
                options={KINDS.map((k) => ({ value: k, label: t(`recruitment.kinds.${k}`) }))}
                placeholder=""
              />
              <Field name="salary" inputMode="decimal" label={t("recruitment.indicativeSalary")} className="w-40" />
              <Field name="wanted_on" type="date" label={t("recruitment.wantedOn")} />
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="out_of_plan" /> {t("recruitment.outOfPlan")}
              </label>
              <TextArea name="justification" label={t("recruitment.justification")} className="w-full" />
            </SubmitForm>
          </div>
        )}
        <nav className="flex flex-wrap gap-2 text-sm" aria-label={t("recruitment.status")}>
          {["", "submitted", "hr_ok", "approved", "draft", "rejected"].map((st) => (
            <a
              key={st}
              href={st ? `?status=${st}` : "?"}
              className={`rounded px-2 py-0.5 ${status === st || (!status && !st) ? "bg-brand-subtle text-brand" : "text-muted"}`}
            >
              {st ? t(`recruitment.requisitionStatus.${st}`) : t("recruitment.all")}
            </a>
          ))}
        </nav>
        {rows.length === 0 ? (
          <EmptyState title={t("recruitment.noRequisition")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-2">{t("recruitment.number")}</th>
                  <th className="p-2">{t("recruitment.job")}</th>
                  <th className="p-2">{t("recruitment.unit")}</th>
                  <th className="p-2">{t("recruitment.reason")}</th>
                  <th className="p-2 text-right">{t("recruitment.indicativeSalary")}</th>
                  <th className="p-2">{t("recruitment.status")}</th>
                  <th className="p-2">{t("recruitment.actions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((rq) => (
                  <tr key={rq.id} className="align-top">
                    <td className="p-2">
                      {rq.number}
                      <div className="text-xs text-muted">{rq.requested_by}</div>
                    </td>
                    <td className="p-2">
                      {rq.job} × {rq.headcount}
                      {rq.out_of_plan && <div className="text-xs text-warning-text">{t("recruitment.outOfPlan")}</div>}
                    </td>
                    <td className="p-2">{rq.unit}</td>
                    <td className="p-2">
                      {rq.reason}
                      {rq.wanted_on && <div className="text-xs text-muted">{formatDate(rq.wanted_on, intl)}</div>}
                    </td>
                    <td className="p-2 text-right">
                      {rq.salary ? `${Number(rq.salary).toLocaleString(intl)} ${rq.currency}` : "—"}
                    </td>
                    <td className="p-2">
                      <Badge tone={REQUISITION_TONE[rq.status]}>{rq.status_label}</Badge>
                      {rq.decision_note && <div className="text-xs text-muted">{rq.decision_note}</div>}
                    </td>
                    <td className="p-2">
                      <div className="flex flex-wrap items-end gap-2">
                        {rq.status === "draft" && (r.manage || uid(rq) !== null) && (
                          <SubmitForm
                            action={requisitionAction}
                            label={t("recruitment.reqActions.submit")}
                            tone="secondary"
                          >
                            <input type="hidden" name="id" value={rq.id} />
                            <input type="hidden" name="action" value="submit" />
                          </SubmitForm>
                        )}
                        {r.approve_requisition && ["submitted", "hr_ok"].includes(rq.status) && (
                          <>
                            <SubmitForm
                              action={requisitionAction}
                              label={t(
                                rq.status === "submitted"
                                  ? "recruitment.reqActions.validate"
                                  : "recruitment.reqActions.approve",
                              )}
                            >
                              <input type="hidden" name="id" value={rq.id} />
                              <input
                                type="hidden"
                                name="action"
                                value={rq.status === "submitted" ? "validate" : "approve"}
                              />
                            </SubmitForm>
                            <SubmitForm
                              action={requisitionAction}
                              label={t("recruitment.reqActions.reject")}
                              tone="secondary"
                            >
                              <input type="hidden" name="id" value={rq.id} />
                              <input type="hidden" name="action" value="reject" />
                              <Field name="note" label={t("recruitment.reasonText")} required className="w-48" />
                            </SubmitForm>
                          </>
                        )}
                        {["draft", "submitted", "approved"].includes(rq.status) && (
                          <SubmitForm
                            action={requisitionAction}
                            label={t("recruitment.reqActions.cancel")}
                            tone="secondary"
                          >
                            <input type="hidden" name="id" value={rq.id} />
                            <input type="hidden" name="action" value="cancel" />
                          </SubmitForm>
                        )}
                      </div>
                    </td>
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
