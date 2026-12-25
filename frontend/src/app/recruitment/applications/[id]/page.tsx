import type { Metadata } from "next";
import Link from "next/link";
import { Picker } from "@/components/picker";

import { Field, Select, TextArea } from "@/components/form";
import { ActionButtons } from "@/components/action-buttons";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate, formatDateTime } from "@/lib/labels";
import { APPLICATION_TONE, applicationDetail, fileUrl, hireForm, lists, me, OFFER_TONE } from "@/lib/recruitment";

import { applicationAction, hire, interviewAction, offerAction, sendMessage, uploadDocument } from "../../actions";
import { RecruitmentTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("recruitment.application") };
}

const RECOMMENDATIONS = ["strong_yes", "yes", "no", "strong_no"];
const OFFER_NEXT: Record<string, string[]> = {
  draft: ["submit", "withdraw"],
  approved: ["send", "withdraw"],
  sent: ["accept", "decline", "withdraw"],
};

/** F08–F15 — one application: candidate, pipeline, interviews, jury evaluation, offer and hire. */
export default async function ApplicationPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let a, home, l;
  try {
    [a, home, l] = await Promise.all([applicationDetail(id), me(entity.id), lists(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const c = a.candidate_detail;
  const open = a.status === "open";
  const manage = a.can_manage;
  const accepted = a.offers.find((o) => o.status === "accepted");
  const form = accepted && a.can_hire && !c.internal ? await hireForm(entity.id).catch(() => null) : null;
  const ev = a.evaluations;
  const mine = ev?.mine;
  const pending = a.offers.find((o) => o.status === "pending_approval");
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("recruitment.title"), href: "/recruitment" },
          { label: a.opening_number, href: `/recruitment/openings/${a.opening_id}` },
          { label: a.candidate },
        ]}
      />
      <RecruitmentTabs current="/recruitment/openings" rights={home.rights} />
      <div className="grid gap-4 p-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <section className="card space-y-2 p-4" aria-labelledby="cand">
            <div className="flex flex-wrap items-center gap-3">
              <h2 id="cand" className="text-lg font-semibold">
                {c.name}
              </h2>
              <Badge tone={APPLICATION_TONE[a.status]}>{a.status_label}</Badge>
              <span className="text-sm text-muted">
                {a.opening} · {a.stage}
                {a.internal ? ` · ${t("recruitment.internal")}` : ""}
                {a.rejection_reason ? ` · ${a.rejection_reason}` : ""}
              </span>
              {a.employee_id && (
                <Link className="ml-auto text-sm text-brand underline" href={`/hr/employees/${a.employee_id}`}>
                  {t("recruitment.employeeFile")}
                </Link>
              )}
            </div>
            {manage && (
              <p className="text-sm">
                {c.email || "—"} · {c.phone || "—"} · {c.city || "—"} · {t("recruitment.source")} : {a.source ?? "—"}
              </p>
            )}
            {manage && (
              <div className="flex flex-wrap items-center gap-3 text-sm">
                {(c.documents ?? []).map((d) => (
                  <a key={d.id} className="text-brand underline" href={fileUrl(`recruitment/documents/${d.id}`)}>
                    {t(`recruitment.docKinds.${d.kind}`)} — {d.name}
                  </a>
                ))}
                <Link className="text-brand underline" href={`/recruitment/candidates?id=${a.candidate_id}`}>
                  {t("recruitment.candidateFile")}
                </Link>
              </div>
            )}
            {manage && (
              <SubmitForm action={uploadDocument} label={t("recruitment.upload")} tone="secondary">
                <input type="hidden" name="id" value={a.candidate_id} />
                <Select
                  name="kind"
                  label={t("recruitment.docKind")}
                  options={["cv", "letter", "diploma", "other"].map((k) => ({
                    value: k,
                    label: t(`recruitment.docKinds.${k}`),
                  }))}
                />
                <input type="file" name="file" className="text-sm" />
              </SubmitForm>
            )}
          </section>

          {manage && open && (
            <section className="card space-y-3 p-4" aria-labelledby="pipe">
              <h2 id="pipe" className="font-semibold">
                {t("recruitment.pipelineTitle")}
              </h2>
              <ActionButtons
                action={applicationAction}
                hidden={{ id: String(a.id), action: "move" }}
                name="stage_id"
                current={String(a.stage_id)}
                choices={a.stages
                  .filter((s) => !["offer", "hired"].includes(s.role))
                  .map((s) => ({ value: String(s.id), label: s.name }))}
              />
              <div className="flex flex-wrap items-end gap-3">
                <SubmitForm action={applicationAction} label={t("recruitment.moveWithComment")} tone="secondary">
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="move" />
                  <Select
                    name="stage_id"
                    label={t("recruitment.toStage")}
                    defaultValue={a.stage_id}
                    options={a.stages
                      .filter((s) => !["offer", "hired"].includes(s.role))
                      .map((s) => ({ value: s.id, label: s.name }))}
                  />
                  <Field name="comment" label={t("recruitment.comment")} />
                </SubmitForm>
                <SubmitForm action={applicationAction} label={t("recruitment.transfer")} tone="secondary">
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="transfer" />
                  <Select
                    name="opening_id"
                    label={t("recruitment.otherOpening")}
                    required
                    options={l.openings
                      .filter((o) => o.id !== a.opening_id)
                      .map((o) => ({ value: o.id, label: `${o.number} — ${o.title}` }))}
                    placeholder=""
                  />
                </SubmitForm>
              </div>
              <div className="flex flex-wrap items-end gap-3 border-t border-line pt-3">
                <SubmitForm action={applicationAction} label={t("recruitment.reject")}>
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="reject" />
                  <Select
                    name="reason_id"
                    label={t("recruitment.rejectionReason")}
                    required
                    options={l.rejections
                      .filter((x) => x.is_active && x.side === "company")
                      .map((x) => ({ value: x.id, label: x.name }))}
                    placeholder=""
                  />
                  <Select
                    name="template_id"
                    label={t("recruitment.messageTemplate")}
                    options={l.templates
                      .filter((x) => x.code.startsWith("REJECT"))
                      .map((x) => ({ value: x.id, label: x.name }))}
                    placeholder={t("recruitment.noMessage")}
                  />
                  <Select
                    name="pool_id"
                    label={t("recruitment.addToPool")}
                    options={l.pools.map((x) => ({ value: x.id, label: x.name }))}
                    placeholder=""
                  />
                </SubmitForm>
                <SubmitForm action={applicationAction} label={t("recruitment.withdraw")} tone="secondary">
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="withdraw" />
                  <Select
                    name="reason_id"
                    label={t("recruitment.rejectionReason")}
                    options={l.rejections
                      .filter((x) => x.side === "candidate")
                      .map((x) => ({ value: x.id, label: x.name }))}
                    placeholder=""
                  />
                </SubmitForm>
              </div>
              <p className="w-full text-xs text-muted">{t("recruitment.rg08Hint")}</p>
            </section>
          )}
          {manage && ["rejected", "withdrawn"].includes(a.status) && (
            <SubmitForm action={applicationAction} label={t("recruitment.reopen")} tone="secondary">
              <input type="hidden" name="id" value={a.id} />
              <input type="hidden" name="action" value="reopen" />
              <Field name="comment" label={t("recruitment.comment")} />
            </SubmitForm>
          )}

          <section className="card space-y-3 p-4" aria-labelledby="iv">
            <h2 id="iv" className="font-semibold">
              {t("recruitment.interviews")}
            </h2>
            {a.interviews.length === 0 && <p className="text-sm text-muted">{t("recruitment.none")}</p>}
            <ul className="space-y-2">
              {a.interviews.map((i) => (
                <li key={i.id} className="rounded border border-line p-2 text-sm">
                  <div className="flex flex-wrap items-center gap-3">
                    <strong>{formatDateTime(i.starts_at, intl)}</strong>
                    <span>
                      {i.minutes} min · {t(`recruitment.modes.${i.mode}`)} · {i.place || "—"}
                    </span>
                    <Badge tone={i.status === "done" ? "success" : i.status === "planned" ? "info" : "neutral"}>
                      {i.status_label}
                    </Badge>
                    <a className="text-brand underline" href={fileUrl(`recruitment/interviews/${i.id}/ics`)}>
                      iCalendar
                    </a>
                  </div>
                  <div className="text-xs text-muted">{i.panel.join(", ")}</div>
                  {i.report && <p className="mt-1 whitespace-pre-line">{i.report}</p>}
                  {manage && i.status === "planned" && (
                    <div className="mt-2 flex flex-wrap items-end gap-2">
                      {["done", "no_show", "cancel"].map((act) => (
                        <SubmitForm
                          key={act}
                          action={interviewAction}
                          label={t(`recruitment.ivActions.${act}`)}
                          tone={act === "done" ? "primary" : "secondary"}
                        >
                          <input type="hidden" name="id" value={i.id} />
                          <input type="hidden" name="action" value={act} />
                        </SubmitForm>
                      ))}
                    </div>
                  )}
                  {manage && i.status === "done" && (
                    <SubmitForm action={interviewAction} label={t("recruitment.saveReport")} tone="secondary">
                      <input type="hidden" name="id" value={i.id} />
                      <input type="hidden" name="action" value="report" />
                      <TextArea
                        name="report"
                        label={t("recruitment.report")}
                        defaultValue={i.report}
                        className="w-full"
                      />
                    </SubmitForm>
                  )}
                </li>
              ))}
            </ul>
            {manage && open && (
              <div className="flex flex-wrap items-center gap-3">
                <SubmitForm
                  action={applicationAction}
                  label={t("recruitment.planInterview")}
                  className="mt-2 flex flex-wrap items-end gap-3"
                >
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="interview" />
                  <Field name="starts_at" type="datetime-local" label={t("recruitment.when")} required />
                  <Field
                    name="minutes"
                    type="number"
                    min={10}
                    defaultValue={45}
                    label={t("recruitment.minutes")}
                    className="w-24"
                  />
                  <Select
                    name="mode"
                    label={t("recruitment.mode")}
                    options={["onsite", "video", "phone"].map((m) => ({
                      value: m,
                      label: t(`recruitment.modes.${m}`),
                    }))}
                  />
                  <Field name="place" label={t("recruitment.placeOrLink")} />
                  <label className="flex flex-col text-sm">
                    {t("recruitment.panel")}
                    <Picker
                      multiple
                      name="panel"
                      options={l.people.map((p) => ({ value: p.id, label: p.name }))}
                      placeholder="—"
                    />
                  </label>
                  <Select
                    name="template_id"
                    label={t("recruitment.inviteCandidate")}
                    options={l.templates
                      .filter((x) => x.code === "INVITE")
                      .map((x) => ({ value: x.id, label: x.name }))}
                    placeholder={t("recruitment.noMessage")}
                  />
                </SubmitForm>
                <p className="mt-1 text-xs text-muted">{t("recruitment.panelDefaultHint")}</p>
              </div>
            )}
          </section>

          {ev && a.scorecard && (
            <section className="card space-y-3 p-4" aria-labelledby="eval">
              <h2 id="eval" className="font-semibold">
                {t("recruitment.evaluation")} — {a.scorecard.name}
              </h2>
              {mine?.submitted_at ? (
                <p className="text-sm">
                  {t("recruitment.mySubmitted", { score: mine.overall ?? "—" })} ·{" "}
                  {t(`recruitment.recommendations.${mine.recommendation}`)}
                </p>
              ) : (
                <SubmitForm
                  action={applicationAction}
                  label={t("recruitment.saveDraft")}
                  tone="secondary"
                  className="flex flex-col gap-2"
                >
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="evaluate" />
                  <table className="text-sm">
                    <tbody>
                      {a.scorecard.criteria.map((cr) => (
                        <tr key={cr.id}>
                          <td className="p-1">
                            {cr.label} <span className="text-xs text-muted">(×{cr.weight})</span>
                          </td>
                          <td className="p-1">
                            <select
                              name={`score_${cr.id}`}
                              className="input"
                              defaultValue={mine?.scores?.[cr.id] ?? ""}
                              aria-label={cr.label}
                            >
                              <option value="">—</option>
                              {[1, 2, 3, 4, 5].map((n) => (
                                <option key={n} value={n}>
                                  {n}
                                </option>
                              ))}
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <Select
                    name="recommendation"
                    label={t("recruitment.recommendation")}
                    defaultValue={mine?.recommendation ?? ""}
                    options={RECOMMENDATIONS.map((r) => ({ value: r, label: t(`recruitment.recommendations.${r}`) }))}
                    placeholder=""
                  />
                  <TextArea name="comment" label={t("recruitment.comment")} defaultValue={mine?.comment ?? ""} />
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" name="submit" value="1" /> {t("recruitment.submitEvaluation")}
                  </label>
                </SubmitForm>
              )}
              {ev.hidden > 0 && (
                <p className="text-sm text-muted">{t("recruitment.hiddenEvaluations", { n: ev.hidden })}</p>
              )}
              {ev.shown.length > 0 && (
                <table className="w-full text-sm">
                  <thead className="text-left text-muted">
                    <tr>
                      <th className="p-1">{t("recruitment.evaluator")}</th>
                      {a.scorecard.criteria.map((cr) => (
                        <th key={cr.id} className="p-1 text-xs">
                          {cr.label}
                        </th>
                      ))}
                      <th className="p-1">{t("recruitment.overall")}</th>
                      <th className="p-1">{t("recruitment.recommendation")}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {ev.shown.map((e) => (
                      <tr key={e.id}>
                        <td className="p-1">
                          {e.evaluator}
                          {e.comment && <div className="text-xs text-muted">{e.comment}</div>}
                        </td>
                        {a.scorecard!.criteria.map((cr) => (
                          <td key={cr.id} className="p-1 text-center">
                            {e.scores[cr.id] ?? "—"}
                          </td>
                        ))}
                        <td className="p-1 font-semibold">{e.overall ?? "—"}</td>
                        <td className="p-1">
                          {e.recommendation ? t(`recruitment.recommendations.${e.recommendation}`) : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
              {ev.average && <p className="text-sm font-semibold">{t("recruitment.average", { score: ev.average })}</p>}
            </section>
          )}

          {manage && (
            <section className="card space-y-3 p-4" aria-labelledby="offer">
              <h2 id="offer" className="font-semibold">
                {t("recruitment.offer")}
              </h2>
              {a.offers.map((o) => (
                <div key={o.id} className="space-y-2 rounded border border-line p-2 text-sm">
                  <div className="flex flex-wrap items-center gap-3">
                    <strong>
                      {Number(o.salary).toLocaleString(intl)} {o.currency}
                    </strong>
                    <span>
                      {t("recruitment.startOn")} {formatDate(o.start_on, intl)} · {o.contract_type_code || "—"} ·{" "}
                      {t("recruitment.respondBy")} {formatDate(o.respond_by, intl)}
                    </span>
                    <Badge tone={OFFER_TONE[o.status]}>{o.status_label}</Badge>
                    <a className="text-brand underline" href={fileUrl(`recruitment/offers/${o.id}/pdf`)}>
                      {t("recruitment.offerLetter")}
                    </a>
                  </div>
                  {o.needs_approval && <p className="text-xs text-warning-text">{t("recruitment.d3Hint")}</p>}
                  {o.note && <p className="text-xs text-muted">{o.note}</p>}
                  <div className="flex flex-wrap items-end gap-2">
                    {(OFFER_NEXT[o.status] ?? []).map((act) => (
                      <SubmitForm
                        key={act}
                        action={offerAction}
                        label={t(`recruitment.offerActions.${act}`)}
                        tone={["submit", "send", "accept"].includes(act) ? "primary" : "secondary"}
                      >
                        <input type="hidden" name="id" value={o.id} />
                        <input type="hidden" name="action" value={act} />
                        {act === "send" && (
                          <Select
                            name="template_id"
                            label={t("recruitment.messageTemplate")}
                            options={l.templates
                              .filter((x) => x.code === "OFFER")
                              .map((x) => ({ value: x.id, label: x.name }))}
                            placeholder={t("recruitment.noMessage")}
                          />
                        )}
                      </SubmitForm>
                    ))}
                  </div>
                </div>
              ))}
              {open && !a.offers.some((o) => !["declined", "expired", "withdrawn"].includes(o.status)) && (
                <SubmitForm action={applicationAction} label={t("recruitment.draftOffer")}>
                  <input type="hidden" name="id" value={a.id} />
                  <input type="hidden" name="action" value="offer" />
                  <Field name="salary" inputMode="decimal" label={t("recruitment.salary")} required className="w-36" />
                  <Field name="start_on" type="date" label={t("recruitment.startOn")} required />
                  <Field name="contract_type_code" label={t("recruitment.contractTypeCode")} className="w-28" />
                  <Field name="ends_on" type="date" label={t("recruitment.endsOn")} />
                  <Field
                    name="probation_months"
                    type="number"
                    min={0}
                    label={t("recruitment.probationMonths")}
                    className="w-24"
                  />
                  <Field name="respond_by" type="date" label={t("recruitment.respondBy")} />
                  <TextArea name="benefits" label={t("recruitment.benefits")} className="w-full" />
                </SubmitForm>
              )}
            </section>
          )}
          {!manage && a.can_approve_offer && pending && (
            <section className="card space-y-2 p-4" aria-labelledby="approve">
              <h2 id="approve" className="font-semibold">
                {t("recruitment.offerToApprove")}
              </h2>
              <p className="text-sm">
                {Number(pending.salary).toLocaleString(intl)} {pending.currency} · {formatDate(pending.start_on, intl)}
              </p>
            </section>
          )}
          {a.can_approve_offer && pending && (
            <div className="flex flex-wrap items-end gap-2">
              <SubmitForm action={offerAction} label={t("recruitment.offerActions.approve")}>
                <input type="hidden" name="id" value={pending.id} />
                <input type="hidden" name="action" value="approve" />
              </SubmitForm>
              <SubmitForm action={offerAction} label={t("recruitment.offerActions.refuse")} tone="secondary">
                <input type="hidden" name="id" value={pending.id} />
                <input type="hidden" name="action" value="refuse" />
                <Field name="note" label={t("recruitment.reasonText")} required />
              </SubmitForm>
            </div>
          )}

          {accepted && a.can_hire && open && (
            <section className="card space-y-2 p-4" aria-labelledby="hire">
              <h2 id="hire" className="font-semibold">
                {t("recruitment.hire")}
              </h2>
              <p className="text-xs text-muted">
                {c.internal ? t("recruitment.hireInternalHint") : t("recruitment.hireHint")}
              </p>
              <SubmitForm action={hire} label={t("recruitment.hireConfirm")}>
                <input type="hidden" name="id" value={accepted.id} />
                {form && (
                  <>
                    <Select
                      name="employee_type_id"
                      label={t("recruitment.employeeType")}
                      required
                      options={form.employee_types.map((x) => ({ value: x.id, label: x.name }))}
                    />
                    <Select
                      name="contract_type"
                      label={t("recruitment.contractType")}
                      required
                      defaultValue={accepted.contract_type_code}
                      options={form.contract_types.map((x) => ({ value: x.code, label: x.name }))}
                    />
                    <Select
                      name="sex"
                      label={t("recruitment.sex")}
                      required
                      options={[
                        { value: "1", label: t("recruitment.sexes.1") },
                        { value: "2", label: t("recruitment.sexes.2") },
                      ]}
                      placeholder=""
                    />
                    <Field name="birth_date" type="date" label={t("recruitment.birthDate")} required />
                    <Field
                      name="nationality"
                      label={t("recruitment.nationality")}
                      required
                      maxLength={2}
                      defaultValue={entity.country ?? ""}
                      className="w-20"
                    />
                    <Field
                      name="weekly_hours"
                      inputMode="decimal"
                      defaultValue="40"
                      label={t("recruitment.weeklyHours")}
                      className="w-24"
                    />
                    <Field name="probation_end" type="date" label={t("recruitment.probationEnd")} />
                    <Field name="confirm_not_duplicate" label={t("recruitment.confirmDuplicate")} />
                  </>
                )}
              </SubmitForm>
            </section>
          )}
        </div>

        <aside className="space-y-4">
          {manage && (
            <section className="card space-y-2 p-4" aria-labelledby="com">
              <h2 id="com" className="font-semibold">
                {t("recruitment.comments")}
              </h2>
              <ul className="space-y-1 text-sm">
                {a.comments.map((cm, i) => (
                  <li key={i}>
                    <span className="text-xs text-muted">
                      {cm.by} · {formatDateTime(cm.at, intl)}
                    </span>
                    <p className="whitespace-pre-line">{cm.text}</p>
                  </li>
                ))}
              </ul>
              <SubmitForm
                action={applicationAction}
                label={t("recruitment.add")}
                tone="secondary"
                className="flex flex-col gap-2"
              >
                <input type="hidden" name="id" value={a.id} />
                <input type="hidden" name="action" value="comment" />
                <TextArea name="text" label={t("recruitment.internalComment")} required />
              </SubmitForm>
            </section>
          )}
          {manage && (
            <section className="card space-y-2 p-4" aria-labelledby="msg">
              <h2 id="msg" className="font-semibold">
                {t("recruitment.messages")}
              </h2>
              <ul className="space-y-1 text-sm">
                {(c.messages ?? []).map((m) => (
                  <li key={m.id}>
                    <span className="text-xs text-muted">
                      {formatDateTime(m.created_at, intl)} · {t(`recruitment.messageStatus.${m.status}`)}
                    </span>
                    <div>{m.subject}</div>
                  </li>
                ))}
              </ul>
              <SubmitForm
                action={sendMessage}
                label={t("recruitment.send")}
                tone="secondary"
                className="flex flex-col gap-2"
              >
                <input type="hidden" name="id" value={a.candidate_id} />
                <input type="hidden" name="application_id" value={a.id} />
                <Select
                  name="template_id"
                  label={t("recruitment.messageTemplate")}
                  options={l.templates.map((x) => ({ value: x.id, label: x.name }))}
                  placeholder={t("recruitment.freeMessage")}
                />
                <Field name="subject" label={t("recruitment.subject")} />
                <TextArea name="body" label={t("recruitment.body")} />
              </SubmitForm>
            </section>
          )}
          <section className="card space-y-2 p-4" aria-labelledby="hist">
            <h2 id="hist" className="font-semibold">
              {t("recruitment.history")}
            </h2>
            <ol className="space-y-1 text-xs">
              {a.moves.map((mv, i) => (
                <li key={i}>
                  {formatDateTime(mv.at, intl)} — {mv.from && mv.from !== mv.to ? `${mv.from} → ` : ""}
                  {mv.to}
                  {mv.status && mv.status !== "open"
                    ? ` (${t(`recruitment.applicationStatus.${mv.status}`)})`
                    : ""} · {mv.by ?? "—"}
                  {mv.comment && <div className="text-muted">{mv.comment}</div>}
                </li>
              ))}
            </ol>
          </section>
        </aside>
      </div>
    </>
  );
}
