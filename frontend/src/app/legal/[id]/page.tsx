import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/labels";
import { RISK_TONE, contactOptions, legalRefs, matter, type LegalRefs, type MatterDetail } from "@/lib/legal";

import { InlineStep, RiskForm, StepForm } from "../forms";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("legal.title") };
}

const OUTCOMES = ["won", "lost", "settled", "withdrawn", "advice_given", "dropped"] as const;
const PARTY_ROLES = ["opponent", "our_counsel", "opposing_counsel", "bailiff", "expert", "witness", "other"] as const;
const HEARING_KINDS = ["hearing", "pre_trial", "deliberation", "expertise", "mediation"] as const;
const DEADLINE_KINDS = ["appeal", "opposition", "cassation", "submission", "payment", "other"] as const;
const COST_KINDS = ["fees", "court", "bailiff", "expert", "damages", "settlement", "other"] as const;

/** Sheet of a matter: summary, risk, parties, hearings, deadlines, costs, journal, and the allowed actions. */
export default async function MatterPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let m: MatterDetail;
  let refs: LegalRefs;
  let contacts: { value: string; label: string }[] = [];
  let members: { value: number; label: string }[] = [];
  try {
    m = await matter(id);
    refs = await legalRefs(m.entity_id);
    const work = m.allowed_actions.includes("party") || m.allowed_actions.includes("cost");
    const assign = m.allowed_actions.includes("assign");
    [contacts, members] = await Promise.all([
      work ? contactOptions(m.entity_id) : [],
      assign
        ? entityMembers(m.entity_id)
            .then((r) => r.map((x) => ({ value: x.id, label: x.name })))
            .catch(() => [])
        : [],
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: MatterDetail["allowed_actions"][number]) => m.allowed_actions.includes(a);
  const money = (v: string | null) =>
    v === null
      ? "—"
      : new Intl.NumberFormat(intl, { style: "currency", currency: m.currency, maximumFractionDigits: 0 }).format(
          Number(v),
        );
  const row = (label: string, value: React.ReactNode) => (
    <div className="grid gap-y-0.5 sm:grid-cols-[10rem_1fr] gap-2 py-1 text-sm">
      <dt className="text-muted">{label}</dt>
      <dd>{value}</dd>
    </div>
  );
  const isAdvice = m.kind === "advice";
  const rules = refs.rules.filter((r) => r.is_active).map((r) => ({ value: r.id, label: r.label }));
  const jurisdictions = refs.jurisdictions.filter((j) => j.is_active).map((j) => ({ value: j.id, label: j.label }));
  const block = "flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0";
  return (
    <>
      <ControlPanel crumbs={[{ label: t("legal.title"), href: "/legal" }, { label: m.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(m.status)}
          steps={flowSteps("matter", String(m.status), (v) => t(`legal.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_24rem]">
        <div className="flex flex-col gap-4">
          <section className="card p-4">
            <div className="flex flex-wrap items-start gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                <span className="font-mono">{m.number}</span> · {m.title}
              </h1>
              {m.confidential && <Badge tone="danger">{t("legal.confidential")}</Badge>}
              {m.inside && m.risk && !isAdvice && <Badge tone={RISK_TONE[m.risk]}>{t(`legal.risk.${m.risk}`)}</Badge>}
            </div>
            {m.description && <p className="mt-2 whitespace-pre-line text-sm">{m.description}</p>}
            <dl className="mt-3">
              {row(t("legal.form.type"), m.type_label)}
              {row(t("legal.owner"), m.owner_name ?? "—")}
              {m.requester_name && row(t("legal.requester"), m.requester_name)}
              {m.wanted_by && row(t("legal.form.wantedBy"), formatDate(m.wanted_by, intl))}
              {m.inside && !isAdvice && (
                <>
                  {row(t("legal.form.jurisdiction"), m.jurisdiction_label ?? "—")}
                  {m.court_reference && row(t("legal.form.courtReference"), m.court_reference)}
                  {m.our_role && row(t("legal.form.ourRole"), t(`legal.role.${m.our_role}`))}
                  {row(t("legal.form.claimed"), money(m.claimed_amount))}
                  {row(t("legal.form.provision"), money(m.provision_amount))}
                  {m.next_review_on && row(t("legal.nextReview"), formatDate(m.next_review_on, intl))}
                </>
              )}
              {m.members.length > 0 && row(t("legal.team"), m.members.map((x) => x.name).join(", "))}
              {m.outcome && row(t("legal.form.outcome"), t(`legal.outcome.${m.outcome}`))}
              {m.outcome_amount && row(t("legal.form.outcomeAmount"), money(m.outcome_amount))}
              {m.summary && row(t("legal.form.summary"), m.summary)}
              {m.status_reason && row(t("legal.reason"), m.status_reason)}
            </dl>
          </section>
          {m.advice && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("legal.form.advice")}</h2>
              <p className="whitespace-pre-line text-sm">{m.advice}</p>
            </section>
          )}
          {m.inside && !isAdvice && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("legal.parties")}</h2>
              {m.parties.length === 0 ? (
                <p className="text-sm text-muted">—</p>
              ) : (
                <ul className="text-sm">
                  {m.parties.map((p) => (
                    <li key={p.id} className="flex items-center gap-2 py-1">
                      <span className="flex-1">
                        {p.name} · <span className="text-muted">{t(`legal.partyRole.${p.role}`)}</span>
                      </span>
                      {can("party") && (
                        <InlineStep id={m.id} step={`parties/${p.id}/remove`} label={t("legal.remove")} />
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
          {m.inside && (m.hearings.length > 0 || can("hearing")) && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("legal.hearings")}</h2>
              <ul className="divide-y divide-line text-sm">
                {m.hearings.map((h) => (
                  <li key={h.id} className="flex flex-col gap-1 py-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium tabular-nums">{formatDateTime(h.starts_at, intl)}</span>
                      <span className="text-muted">
                        {t(`legal.hearingKind.${h.kind}`)}
                        {h.jurisdiction && ` · ${h.jurisdiction}`}
                        {h.room && ` · ${h.room}`}
                      </span>
                      <Badge tone={h.status === "scheduled" ? "brand" : h.status === "held" ? "success" : "neutral"}>
                        {t(`legal.hearingStatus.${h.status}`)}
                      </Badge>
                    </div>
                    {(h.report || h.reason) && <p className="text-muted">{h.report || h.reason}</p>}
                    {h.status === "scheduled" && can("hearing") && (
                      <div className="flex flex-wrap gap-2">
                        <DialogSlot label={t("legal.hold")} icon={false} tone="secondary">
                          <StepForm id={m.id} step={`hearings/${h.id}/hold`} label={t("legal.hold")}>
                            <TextArea name="report" required label={t("legal.form.report")} />
                          </StepForm>
                        </DialogSlot>
                        <DialogSlot label={t("legal.postpone")} icon={false} tone="secondary">
                          <StepForm id={m.id} step={`hearings/${h.id}/postpone`} label={t("legal.postpone")} datetime>
                            <Field name="new_start" type="datetime-local" required label={t("legal.form.newDate")} />
                            <Field name="reason" label={t("legal.reason")} />
                          </StepForm>
                        </DialogSlot>
                        <DialogSlot label={t("legal.cancelHearing")} icon={false} tone="secondary">
                          <StepForm id={m.id} step={`hearings/${h.id}/cancel`} label={t("legal.cancelHearing")}>
                            <Field name="reason" required label={t("legal.reason")} />
                          </StepForm>
                        </DialogSlot>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {m.inside && (m.deadlines.length > 0 || can("deadline")) && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("legal.deadlines")}</h2>
              <ul className="divide-y divide-line text-sm">
                {m.deadlines.map((d) => (
                  <li key={d.id} className="flex flex-wrap items-center gap-2 py-2">
                    <span className="flex-1">
                      {d.title} · <span className="text-muted">{t(`legal.deadlineKind.${d.kind}`)}</span>
                      {d.owner && <span className="text-muted"> · {d.owner}</span>}
                    </span>
                    <Badge tone={d.status === "open" ? "warning" : d.status === "done" ? "success" : "neutral"}>
                      {formatDate(d.due_on, intl)} · {t(`legal.deadlineStatus.${d.status}`)}
                      {d.rule && <span className="text-muted"> · {d.rule}</span>}
                    </Badge>
                    {d.status === "open" && can("deadline") && (
                      <>
                        <InlineStep id={m.id} step={`deadlines/${d.id}/done`} label={t("legal.done_")} />
                        <InlineStep
                          id={m.id}
                          step={`deadlines/${d.id}/drop`}
                          label={t("legal.drop")}
                          reason={t("legal.reason")}
                        />
                      </>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {m.inside && (m.costs.length > 0 || can("cost")) && (
            <section className="card p-4">
              <h2 className="mb-2 font-medium">{t("legal.costs")}</h2>
              <table className="w-full text-sm">
                <tbody>
                  {m.costs.map((c) => (
                    <tr key={c.id} className="border-t border-line first:border-0">
                      <td className="py-1">{formatDate(c.spent_on, intl)}</td>
                      <td>
                        {t(`legal.costKind.${c.kind}`)}
                        {c.supplier && ` · ${c.supplier}`}
                        {c.reference && ` · ${c.reference}`}
                      </td>
                      <td className="text-right tabular-nums">{money(c.amount)}</td>
                      <td className="text-right">
                        {c.paid ? (
                          <Badge tone="success">{t("legal.paid")}</Badge>
                        ) : can("cost") ? (
                          <InlineStep id={m.id} step={`costs/${c.id}/paid`} label={t("legal.markPaid")} />
                        ) : (
                          <Badge tone="warning">{t("legal.unpaid")}</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
          )}
          <section className="card p-4">
            <h2 className="mb-2 font-medium">{t("legal.journal")}</h2>
            <ul className="flex flex-col gap-2 text-sm">
              {m.notes.map((n) => (
                <li key={n.id} className={n.automatic ? "text-muted" : ""}>
                  <span className="tabular-nums">{formatDateTime(n.at, intl)}</span>
                  {n.author && ` · ${n.author}`} — <span className="whitespace-pre-line">{n.text}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
        <aside className="card flex h-fit flex-col gap-4 p-4">
          {m.allowed_actions.length === 0 && <p className="text-sm text-muted">{t("legal.noAction")}</p>}
          {can("assign") && (
            <div className={block}>
              <StepForm id={m.id} step="assign" label={t("legal.assign")} primary={m.status === "requested"}>
                <Select
                  picker
                  name="owner_id"
                  required
                  label={t("legal.owner")}
                  placeholder="—"
                  options={members}
                  defaultValue={m.owner_id ?? ""}
                />
              </StepForm>
            </div>
          )}
          {can("update") && (
            <details className={block} open={isAdvice}>
              <summary className="cursor-pointer font-medium">
                {isAdvice ? t("legal.form.advice") : t("legal.riskTitle")}
              </summary>
              <RiskForm
                id={m.id}
                advice={isAdvice}
                jurisdictions={jurisdictions}
                values={{
                  risk: m.risk ?? "possible",
                  claimed: m.claimed_amount ?? "",
                  provision: m.provision_amount ?? "",
                  reference: m.court_reference ?? "",
                  role: m.our_role ?? "other",
                  jurisdiction: m.jurisdiction_id ? String(m.jurisdiction_id) : "",
                  adviceText: m.advice,
                }}
              />
            </details>
          )}
          {can("note") && (
            <DialogSlot label={t("legal.addNote")} icon={false} tone="secondary">
              <StepForm id={m.id} step="notes" label={t("legal.add")}>
                <TextArea name="text" required label={t("legal.form.note")} />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="internal" defaultChecked /> {t("legal.form.internal")}
                </label>
              </StepForm>
            </DialogSlot>
          )}
          {can("party") && !isAdvice && (
            <DialogSlot label={t("legal.addParty")} icon={false} tone="secondary">
              <StepForm id={m.id} step="parties" label={t("legal.add")}>
                <Select
                  picker
                  name="contact_id"
                  required
                  label={t("legal.form.contact")}
                  placeholder="—"
                  options={contacts}
                />
                <Select
                  name="role"
                  required
                  label={t("legal.form.partyRole")}
                  options={PARTY_ROLES.map((r) => ({ value: r, label: t(`legal.partyRole.${r}`) }))}
                />
              </StepForm>
            </DialogSlot>
          )}
          {can("hearing") && !isAdvice && (
            <DialogSlot label={t("legal.addHearing")} icon={false} tone="secondary">
              <StepForm id={m.id} step="hearings" label={t("legal.add")} datetime>
                <Field name="starts_at" type="datetime-local" required label={t("legal.form.date")} />
                <Select
                  name="kind"
                  label={t("legal.form.hearingKind")}
                  options={HEARING_KINDS.map((k) => ({ value: k, label: t(`legal.hearingKind.${k}`) }))}
                />
                <Select
                  name="jurisdiction_id"
                  label={t("legal.form.jurisdiction")}
                  placeholder="—"
                  options={jurisdictions}
                />
                <Field name="room" label={t("legal.form.room")} />
              </StepForm>
            </DialogSlot>
          )}
          {can("deadline") && (
            <DialogSlot label={t("legal.addDeadline")} icon={false} tone="secondary">
              <StepForm id={m.id} step="deadlines" label={t("legal.add")}>
                {rules.length > 0 && (
                  <>
                    <Select name="rule_id" label={t("legal.form.rule")} placeholder="—" options={rules} />
                    <Field name="start_on" type="date" label={t("legal.form.startOn")} />
                    <p className="text-xs text-muted">{t("legal.form.ruleHelp")}</p>
                  </>
                )}
                <Field name="title" label={t("legal.form.title")} />
                <Select
                  name="kind"
                  label={t("legal.form.deadlineKind")}
                  options={DEADLINE_KINDS.map((k) => ({ value: k, label: t(`legal.deadlineKind.${k}`) }))}
                />
                <Field name="due_on" type="date" label={t("legal.form.dueOn")} />
              </StepForm>
            </DialogSlot>
          )}
          {can("cost") && (
            <DialogSlot label={t("legal.addCost")} icon={false} tone="secondary">
              <StepForm id={m.id} step="costs" label={t("legal.add")}>
                <Select
                  name="kind"
                  required
                  label={t("legal.form.costKind")}
                  options={COST_KINDS.map((k) => ({ value: k, label: t(`legal.costKind.${k}`) }))}
                />
                <Field name="amount" type="number" min="0" step="any" required label={t("legal.form.amount")} />
                <Field name="spent_on" type="date" label={t("legal.form.date")} />
                <Select picker name="supplier_id" label={t("legal.form.supplier")} placeholder="—" options={contacts} />
                <Field name="reference" label={t("legal.form.invoice")} />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" name="paid" /> {t("legal.paid")}
                </label>
              </StepForm>
            </DialogSlot>
          )}
          {can("close") && (
            <DialogSlot label={t("legal.close")} icon={false} tone="secondary">
              <StepForm id={m.id} step="close" label={t("legal.close")} primary>
                <Select
                  name="outcome"
                  required
                  label={t("legal.form.outcome")}
                  defaultValue={isAdvice ? "advice_given" : ""}
                  placeholder="—"
                  options={OUTCOMES.map((o) => ({ value: o, label: t(`legal.outcome.${o}`) }))}
                />
                {!isAdvice && (
                  <Field name="outcome_amount" type="number" min="0" step="any" label={t("legal.form.outcomeAmount")} />
                )}
                <TextArea name="summary" label={t("legal.form.summary")} />
              </StepForm>
            </DialogSlot>
          )}
          {(can("suspend") || can("resume")) && (
            <div className={block}>
              {can("suspend") ? (
                <StepForm id={m.id} step="suspend" label={t("legal.suspend")}>
                  <Field name="reason" required label={t("legal.reason")} />
                </StepForm>
              ) : (
                <StepForm id={m.id} step="resume" label={t("legal.resume")} />
              )}
            </div>
          )}
          {can("reopen") && (
            <div className={block}>
              <StepForm id={m.id} step="reopen" label={t("legal.reopen")}>
                <Field name="reason" required label={t("legal.reason")} />
              </StepForm>
            </div>
          )}
          {can("cancel") && (
            <DialogSlot label={t("legal.cancel")} icon={false} tone="secondary">
              <StepForm id={m.id} step="cancel" label={t("legal.cancel")}>
                <Field name="reason" required label={t("legal.reason")} />
              </StepForm>
            </DialogSlot>
          )}
        </aside>
      </div>
    </>
  );
}
