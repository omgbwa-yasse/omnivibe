import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { entityMembers } from "@/lib/api";
import {
  SEVERITY_TONE,
  auditDetail,
  auditDocuments,
  auditTime,
  type AuditDetail,
  type AuditDocumentRow,
  type AuditTime,
  type FindingRow,
} from "@/lib/internal-audit";
import { formatDate, formatDateTime } from "@/lib/labels";

import { AuditForm, DocumentUpload } from "../forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.title") };
}

const RESULTS = ["pending", "conform", "nonconform", "observation", "na"] as const;
const SEVERITIES = ["major", "minor", "observation", "opportunity"] as const;
const OPINIONS = ["satisfactory", "needs_improvement", "unsatisfactory"] as const;
const ACTIVITIES = ["planning", "fieldwork", "reporting", "followup", "other"] as const;

/** Sheet of an engagement: scoping, team, work programme, findings and responses, actions, journal. */
export default async function AuditPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let a: AuditDetail;
  let people: { value: number; label: string }[] = [];
  let docs: AuditDocumentRow[] | null = null;
  let time: AuditTime | null = null;
  try {
    a = await auditDetail(id);
    // Working papers (add-ons): only the audit team and managers get them; others see nothing.
    [docs, time] = await Promise.all([
      auditDocuments(id)
        .then((r) => r.data)
        .catch(() => null),
      auditTime(id).catch(() => null),
    ]);
    const needPeople = ["team", "update", "action"].some((x) => a.allowed_actions.includes(x as never));
    people = needPeople
      ? await entityMembers(a.entity_id)
          .then((r) => r.map((m) => ({ value: m.id, label: m.name })))
          .catch(() => [])
      : [];
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (x: AuditDetail["allowed_actions"][number]) => a.allowed_actions.includes(x);
  const base = `audits/${a.id}`;
  const row = (label: string, value: React.ReactNode) => (
    <div className="grid gap-y-0.5 sm:grid-cols-[10rem_1fr] gap-2 py-1 text-sm">
      <dt className="text-muted">{label}</dt>
      <dd className="whitespace-pre-line">{value || "—"}</dd>
    </div>
  );
  const card = "card flex flex-col gap-3 p-4";
  const sevOpts = SEVERITIES.map((s) => ({ value: s, label: t(`internalAudit.severity.${s}`) }));
  const checkOpts = a.checks.map((c) => ({ value: c.id, label: `${c.order}. ${c.question.slice(0, 60)}` }));
  const findingBlock = (f: FindingRow) => (
    <li key={f.id} className="flex flex-col gap-2 px-4 py-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-sm">{f.ref}</span>
        <span className="font-medium">{f.title}</span>
        <Badge tone={SEVERITY_TONE[f.severity]}>{t(`internalAudit.severity.${f.severity}`)}</Badge>
        {f.nc_reference && <Badge tone="info">{t("internalAudit.nc", { n: f.nc_reference })}</Badge>}
      </div>
      <dl>
        {(["condition", "criteria", "cause", "effect", "recommendation"] as const)
          .filter((k) => f[k])
          .map((k) => (
            <div key={k}>{row(t(`internalAudit.finding.${k}`), f[k])}</div>
          ))}
      </dl>
      {f.agreed !== null ? (
        <p className="rounded-md bg-surface-2 p-2 text-sm">
          <strong>{t(f.agreed ? "internalAudit.agreed" : "internalAudit.riskAccepted")}</strong>
          {f.response && ` — ${f.response}`}
          {f.response_by && <span className="text-muted"> ({f.response_by})</span>}
        </p>
      ) : (
        ["major", "minor"].includes(f.severity) &&
        a.status === "reporting" && <p className="text-sm text-warning">{t("internalAudit.awaitingResponse")}</p>
      )}
      {can("respond") && f.agreed === null && (
        <div>
          <AuditForm path={`${base}/findings/${f.id}/respond`} label={t("internalAudit.respond")}>
            <Select
              id={`agreed-${f.id}`}
              name="agreed"
              label={t("internalAudit.form.agreed")}
              options={[
                { value: "true", label: t("internalAudit.agreed") },
                { value: "false", label: t("internalAudit.riskAccepted") },
              ]}
            />
            <TextArea
              id={`response-${f.id}`}
              name="response"
              rows={2}
              label={t("internalAudit.form.response")}
              hint={t("internalAudit.form.responseHint")}
            />
          </AuditForm>
        </div>
      )}
      {f.actions.length > 0 && (
        <ul className="flex flex-col gap-2 border-l-2 border-line pl-3">
          {f.actions.map((x) => (
            <li key={x.id} className="flex flex-col gap-1 text-sm">
              <p>
                {x.description} · <span className="text-muted">{x.owner}</span> · {formatDate(x.due_on, intl)}{" "}
                <Badge tone={x.status === "verified" ? "success" : x.status === "implemented" ? "info" : "warning"}>
                  {t(`internalAudit.actionStatus.${x.status}`)}
                </Badge>
              </p>
              {x.evidence && <p className="text-muted">{t("internalAudit.evidence", { text: x.evidence })}</p>}
              {x.review_note && <p className="text-muted">{t("internalAudit.reviewNote", { text: x.review_note })}</p>}
              {x.can_implement && (
                <AuditForm path={`actions/${x.id}/implement`} label={t("internalAudit.implement")} inline>
                  <input
                    name="evidence"
                    aria-label={t("internalAudit.form.evidence")}
                    placeholder={t("internalAudit.form.evidence")}
                    className="input h-9 w-64"
                  />
                </AuditForm>
              )}
              {x.can_verify && (
                <div className="flex flex-wrap gap-2">
                  <AuditForm path={`actions/${x.id}/verify`} label={t("internalAudit.verify")} inline>
                    <input type="hidden" name="accepted" value="true" />
                  </AuditForm>
                  <AuditForm path={`actions/${x.id}/verify`} label={t("internalAudit.reject")} inline>
                    <input type="hidden" name="accepted" value="false" />
                    <input
                      name="note"
                      aria-label={t("internalAudit.form.reason")}
                      placeholder={t("internalAudit.form.reason")}
                      className="input h-9 w-48"
                    />
                  </AuditForm>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      <div className="flex flex-wrap gap-2">
        {can("nc") && ["major", "minor"].includes(f.severity) && !f.nc_reference && (
          <AuditForm path={`${base}/findings/${f.id}/nc`} label={t("internalAudit.raiseNc")} inline />
        )}
      </div>
      {can("action") && f.agreed !== false && (
        <div>
          <AuditForm path={`${base}/findings/${f.id}/actions`} label={t("internalAudit.addAction")}>
            <TextArea id={`desc-${f.id}`} name="description" rows={2} required label={t("internalAudit.form.action")} />
            <Select
              picker
              id={`owner-${f.id}`}
              name="owner_id"
              required
              label={t("internalAudit.form.owner")}
              placeholder="—"
              options={people}
            />
            <Field id={`due-${f.id}`} name="due_on" type="date" required label={t("internalAudit.form.dueOn")} />
          </AuditForm>
        </div>
      )}
      {can("finding") && (
        <div>
          <AuditForm path={`${base}/findings/${f.id}/update`} label={t("internalAudit.edit")}>
            <Field
              id={`t-${f.id}`}
              name="title"
              required
              label={t("internalAudit.form.title")}
              defaultValue={f.title}
            />
            <Select
              id={`s-${f.id}`}
              name="severity"
              label={t("internalAudit.form.severity")}
              options={sevOpts}
              defaultValue={f.severity}
            />
            {(["condition", "criteria", "cause", "effect", "recommendation"] as const).map((k) => (
              <TextArea
                key={k}
                id={`${k}-${f.id}`}
                name={k}
                rows={2}
                label={t(`internalAudit.finding.${k}`)}
                defaultValue={f[k]}
              />
            ))}
          </AuditForm>
        </div>
      )}
    </li>
  );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("internalAudit.title"), href: "/internal-audit" }, { label: a.number }]} />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(a.status)}
          steps={flowSteps("audit", String(a.status), (v) => t(`internalAudit.status.${v}`))}
        />
      </div>
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <div className="flex flex-col gap-4">
          <section className={card}>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-lg font-semibold">
                <span className="font-mono">{a.number}</span> · {a.title}
              </h1>
              {a.opinion && <Badge tone="neutral">{t(`internalAudit.opinion.${a.opinion}`)}</Badge>}
            </div>
            <dl>
              {row(t("internalAudit.form.type"), a.type_label)}
              {row(t("internalAudit.form.area"), a.area_label)}
              {row(t("internalAudit.unit"), a.unit_name)}
              {row(t("internalAudit.form.lead"), a.lead_name)}
              {row(t("internalAudit.form.team"), a.team.map((m) => m.name).join(", "))}
              {row(t("internalAudit.form.auditee"), a.auditee_name)}
              {row(
                t("internalAudit.dates"),
                [a.planned_start, a.planned_end].map((d) => (d ? formatDate(d, intl) : "…")).join(" → "),
              )}
              {a.response_due_on && row(t("internalAudit.responseDue"), formatDate(a.response_due_on, intl))}
              {a.issued_on && row(t("internalAudit.issuedOn"), formatDate(a.issued_on, intl))}
              {row(t("internalAudit.form.objectives"), a.objectives)}
              {row(t("internalAudit.form.scope"), a.scope)}
              {row(t("internalAudit.form.criteria"), a.criteria)}
              {a.conclusion && row(t("internalAudit.form.conclusion"), a.conclusion)}
              {a.cancel_reason && row(t("internalAudit.cancelReason"), a.cancel_reason)}
            </dl>
          </section>

          {a.working_papers && a.status !== "planned" && (
            <section className="card">
              <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.programme")}</h2>
              <ul className="divide-y divide-line">
                {a.checks.map((c) => (
                  <li key={c.id} className="flex flex-col gap-2 px-4 py-3 text-sm">
                    <p>
                      <span className="text-muted">{c.order}.</span> {c.question}
                      {c.reference && <span className="text-muted"> · {c.reference}</span>}{" "}
                      <Badge
                        tone={c.result === "nonconform" ? "danger" : c.result === "pending" ? "warning" : "neutral"}
                      >
                        {t(`internalAudit.result.${c.result}`)}
                      </Badge>
                    </p>
                    {c.notes && <p className="whitespace-pre-line text-muted">{c.notes}</p>}
                    {can("check") && (
                      <AuditForm path={`${base}/checks/${c.id}/record`} label={t("internalAudit.save")} inline>
                        <select
                          name="result"
                          defaultValue={c.result}
                          aria-label={t("internalAudit.form.result")}
                          className="input h-9 w-40"
                        >
                          {RESULTS.map((r) => (
                            <option key={r} value={r}>
                              {t(`internalAudit.result.${r}`)}
                            </option>
                          ))}
                        </select>
                        <input
                          name="notes"
                          defaultValue={c.notes}
                          aria-label={t("internalAudit.form.notes")}
                          placeholder={t("internalAudit.form.notes")}
                          className="input h-9 min-w-48 flex-1"
                        />
                      </AuditForm>
                    )}
                  </li>
                ))}
              </ul>
              {can("check") && (
                <div className="border-t border-line p-4">
                  <AuditForm path={`${base}/checks`} label={t("internalAudit.addCheck")} inline>
                    <input
                      name="question"
                      aria-label={t("internalAudit.form.question")}
                      placeholder={t("internalAudit.form.question")}
                      className="input h-9 min-w-64 flex-1"
                    />
                    <input
                      name="reference"
                      aria-label={t("internalAudit.form.reference")}
                      placeholder={t("internalAudit.form.reference")}
                      className="input h-9 w-40"
                    />
                  </AuditForm>
                </div>
              )}
            </section>
          )}

          {(a.findings.length > 0 || can("finding")) && (
            <section className="card">
              <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.findings")}</h2>
              {a.findings.length === 0 ? (
                <p className="px-4 py-3 text-sm text-muted">{t("internalAudit.noFinding")}</p>
              ) : (
                <ul className="divide-y divide-line">{a.findings.map(findingBlock)}</ul>
              )}
              {can("finding") && (
                <div>
                  <div className="pt-3">
                    <AuditForm path={`${base}/findings`} label={t("internalAudit.addFinding")}>
                      <Field name="title" required label={t("internalAudit.form.title")} />
                      <Select
                        name="severity"
                        label={t("internalAudit.form.severity")}
                        options={sevOpts}
                        defaultValue="minor"
                      />
                      {checkOpts.length > 0 && (
                        <Select
                          name="test_item_id"
                          label={t("internalAudit.form.test")}
                          placeholder="—"
                          options={checkOpts}
                        />
                      )}
                      {(["condition", "criteria", "cause", "effect", "recommendation"] as const).map((k) => (
                        <TextArea key={k} name={k} rows={2} label={t(`internalAudit.finding.${k}`)} />
                      ))}
                    </AuditForm>
                  </div>
                </div>
              )}
            </section>
          )}

          {docs && (
            <section className="card">
              <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.docs.heading")}</h2>
              {can("note") && (
                <div className="border-b border-line p-4">
                  <DocumentUpload auditId={a.id} />
                </div>
              )}
              {docs.length === 0 ? (
                <p className="px-4 py-3 text-sm text-muted">{t("internalAudit.docs.none")}</p>
              ) : (
                <ul className="divide-y divide-line">
                  {docs.map((d) => (
                    <li key={d.id} className="flex flex-wrap items-center gap-3 px-4 py-2 text-sm">
                      <a href={`/internal-audit/documents/${d.id}`} target="_blank" rel="noopener" className="link">
                        {d.title}
                      </a>
                      <span className="text-muted">
                        {Math.max(1, Math.round(d.size / 1024))} Ko · {d.uploaded_by ?? "—"} ·{" "}
                        {formatDate(d.created_at, intl)}
                      </span>
                      {can("note") && (
                        <span className="ms-auto">
                          <AuditForm
                            path={`documents/${d.id}`}
                            method="DELETE"
                            label={t("internalAudit.docs.remove")}
                            confirm={t("internalAudit.docs.removeConfirm", { name: d.title })}
                            inline
                          />
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {time && (
            <section className="card">
              <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.time.heading")}</h2>
              <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1 border-b border-line px-4 py-3 text-sm">
                <span>
                  {t("internalAudit.time.spent")} : <strong>{Number(time.summary.spent)} h</strong>
                </span>
                <span>
                  {t("internalAudit.time.budget")} :{" "}
                  <strong>{time.summary.budget ? `${Number(time.summary.budget)} h` : "—"}</strong>
                </span>
                {time.summary.used_rate !== null && (
                  <span className={time.summary.used_rate > 100 ? "text-danger" : "text-muted"}>
                    {t("internalAudit.time.used", { rate: time.summary.used_rate })}
                  </span>
                )}
                {can("team") && (
                  <span className="ms-auto">
                    <AuditForm path={`${base}/budget`} label={t("internalAudit.time.setBudget")} inline>
                      <input
                        name="budget_hours"
                        type="number"
                        min="1"
                        step="0.5"
                        defaultValue={time.summary.budget ? Number(time.summary.budget) : ""}
                        aria-label={t("internalAudit.time.budget")}
                        className="input h-9 w-24"
                      />
                    </AuditForm>
                  </span>
                )}
              </div>
              {can("note") && (
                <div className="border-b border-line p-4">
                  <AuditForm path={`${base}/time`} label={t("internalAudit.time.log")} inline>
                    <input
                      name="date"
                      type="date"
                      required
                      defaultValue={new Date().toISOString().slice(0, 10)}
                      aria-label={t("internalAudit.time.date")}
                      className="input h-9"
                    />
                    <input
                      name="hours"
                      type="number"
                      min="0.25"
                      max="24"
                      step="0.25"
                      required
                      aria-label={t("internalAudit.time.hours")}
                      placeholder={t("internalAudit.time.hours")}
                      className="input h-9 w-24"
                    />
                    <select name="activity" aria-label={t("internalAudit.time.activity")} className="input h-9">
                      {ACTIVITIES.map((x) => (
                        <option key={x} value={x}>
                          {t(`internalAudit.time.activities.${x}`)}
                        </option>
                      ))}
                    </select>
                    <input
                      name="note"
                      aria-label={t("internalAudit.form.note")}
                      placeholder={t("internalAudit.form.note")}
                      className="input h-9 min-w-40 flex-1"
                    />
                  </AuditForm>
                </div>
              )}
              <ul className="divide-y divide-line">
                {time.data.slice(0, 30).map((e) => (
                  <li key={e.id} className="flex flex-wrap gap-3 px-4 py-2 text-sm">
                    <span className="w-24 text-muted">{formatDate(e.date, intl)}</span>
                    <span className="w-14 font-medium">{Number(e.hours)} h</span>
                    <span>{t(`internalAudit.time.activities.${e.activity}`)}</span>
                    <span className="text-muted">{e.auditor ?? "—"}</span>
                    {e.note && <span className="text-muted">— {e.note}</span>}
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="card">
            <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.journal")}</h2>
            {can("note") && (
              <div className="border-b border-line p-4">
                <AuditForm path={`${base}/notes`} label={t("internalAudit.add")} inline>
                  <input
                    name="text"
                    aria-label={t("internalAudit.form.note")}
                    placeholder={t("internalAudit.form.note")}
                    className="input h-9 min-w-64 flex-1"
                  />
                </AuditForm>
              </div>
            )}
            <ul className="divide-y divide-line">
              {a.notes.map((n) => (
                <li key={n.id} className="px-4 py-2 text-sm">
                  <span className="text-muted">
                    {formatDateTime(n.at, intl)} · {n.author ?? "—"}
                  </span>
                  <p className={n.automatic ? "text-muted" : ""}>{n.text}</p>
                </li>
              ))}
            </ul>
          </section>
        </div>

        <aside className="flex h-fit flex-col gap-4">
          {(can("start") || can("draft") || can("issue") || can("close")) && (
            <section className={card}>
              <h2 className="font-medium">{t("internalAudit.nextStep")}</h2>
              {can("start") && <AuditForm path={`${base}/start`} label={t("internalAudit.start")} primary />}
              {can("draft") && (
                <AuditForm
                  path={`${base}/draft`}
                  label={t("internalAudit.draft")}
                  primary
                  confirm={t("internalAudit.confirmDraft")}
                />
              )}
              {can("issue") && (
                <AuditForm
                  path={`${base}/issue`}
                  label={t("internalAudit.issue")}
                  primary
                  confirm={t("internalAudit.confirmIssue")}
                />
              )}
              {can("close") && <AuditForm path={`${base}/close`} label={t("internalAudit.close")} primary />}
            </section>
          )}
          {can("opinion") && (
            <div>
              <AuditForm path={`${base}/opinion`} label={t("internalAudit.opinionTitle")}>
                <Select
                  name="opinion"
                  required
                  label={t("internalAudit.form.opinion")}
                  defaultValue={a.opinion || undefined}
                  options={OPINIONS.map((o) => ({ value: o, label: t(`internalAudit.opinion.${o}`) }))}
                />
                <TextArea
                  name="conclusion"
                  rows={4}
                  label={t("internalAudit.form.conclusion")}
                  defaultValue={a.conclusion}
                />
              </AuditForm>
            </div>
          )}
          {can("team") && (
            <div>
              <AuditForm path={`${base}/team`} label={t("internalAudit.teamTitle")}>
                <Select
                  picker
                  id="t-lead"
                  name="lead_id"
                  required
                  label={t("internalAudit.form.lead")}
                  options={people}
                  defaultValue={a.lead_id}
                />
                <Select
                  picker
                  id="t-team"
                  name="team_ids"
                  multiple
                  label={t("internalAudit.form.team")}
                  options={people}
                  defaultValue={a.team.map((m) => String(m.id))}
                />
              </AuditForm>
            </div>
          )}
          {can("update") && (
            <div>
              <AuditForm path={base} method="PATCH" label={t("internalAudit.scoping")}>
                <Field
                  id="u-title"
                  name="title"
                  required
                  label={t("internalAudit.form.title")}
                  defaultValue={a.title}
                />
                <Select
                  picker
                  id="u-auditee"
                  name="auditee_id"
                  label={t("internalAudit.form.auditee")}
                  placeholder="—"
                  options={people}
                  defaultValue={a.auditee_id ?? ""}
                />
                <div className="grid grid-cols-2 gap-3">
                  <Field
                    id="u-start"
                    name="planned_start"
                    type="date"
                    label={t("internalAudit.form.start")}
                    defaultValue={a.planned_start ?? ""}
                  />
                  <Field
                    id="u-end"
                    name="planned_end"
                    type="date"
                    label={t("internalAudit.form.end")}
                    defaultValue={a.planned_end ?? ""}
                  />
                </div>
                {(["objectives", "scope", "criteria"] as const).map((k) => (
                  <TextArea
                    key={k}
                    id={`u-${k}`}
                    name={k}
                    rows={2}
                    label={t(`internalAudit.form.${k}`)}
                    defaultValue={a[k]}
                  />
                ))}
              </AuditForm>
            </div>
          )}
          {can("cancel") && (
            <div>
              <AuditForm path={`${base}/cancel`} label={t("internalAudit.cancel")}>
                <Field id="c-reason" name="reason" required label={t("internalAudit.form.reason")} />
              </AuditForm>
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
