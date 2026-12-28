import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate, formatDateTime, today } from "@/lib/labels";
import { ACTION_TONE, type Cause, incident, KIND_TONE, me } from "@/lib/ohs";

import { incidentStep, saveCause, updateVictim } from "../../actions";
import { Files } from "../../files";
import { OhsTabs } from "../../tabs";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const i = await incident(id).catch(() => null);
  return { title: i?.number ?? (await getT()).t("ohs.tabs.incidents") };
}

function Tree({ causes, parent, depth }: { causes: Cause[]; parent: string | null; depth: number }) {
  const children = causes.filter((c) => c.parent === parent);
  if (!children.length) return null;
  return (
    <ul className={depth ? "ms-5 border-s border-line ps-3" : ""}>
      {children.map((c) => (
        <li key={c.id} className="py-0.5">
          <span className="font-mono text-xs text-muted">{c.id}</span> {c.label}
          <Tree causes={causes} parent={c.id} depth={depth + 1} />
        </li>
      ))}
    </ul>
  );
}

/** F05–F08 — incident record: victims, witnesses, investigation and cause tree, declaration, actions, closing. */
export default async function IncidentPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let i, mine;
  try {
    [i, mine] = await Promise.all([incident(id), me(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => i.allowed_actions.includes(a);
  const emps =
    can("victim") || can("action") || can("investigate")
      ? await listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] }))
      : { data: [] };
  const empOptions = emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }));
  const hidden = (step: string) => (
    <>
      <input type="hidden" name="id" value={i.id} />
      <input type="hidden" name="step" value={step} />
    </>
  );
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("ohs.title"), href: "/ohs" },
          { label: t("ohs.tabs.incidents"), href: "/ohs/incidents" },
          { label: i.number },
        ]}
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(i.status)}
          steps={flowSteps("incident", String(i.status), (v) => t(`ohs.status.${v}`))}
        />
      </div>
      <OhsTabs current="/ohs/incidents" rights={mine.rights} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_20rem]">
        <div className="space-y-4">
          <section className="card p-4">
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <h1 className="text-xl font-semibold">
                {i.number} — {i.title}
              </h1>
              <Badge tone={KIND_TONE[i.kind] ?? "neutral"}>{t(`ohs.kinds.${i.kind}`)}</Badge>
            </div>
            <dl className="grid gap-y-0.5 sm:grid-cols-[10rem_1fr] gap-x-3 gap-y-1 text-sm">
              <dt className="text-muted">{t("ohs.occurredAt")}</dt>
              <dd>{formatDateTime(i.occurred_at, intl)}</dd>
              <dt className="text-muted">{t("ohs.site")}</dt>
              <dd>{[i.site, i.zone].filter(Boolean).join(" / ")}</dd>
              <dt className="text-muted">{t("ohs.reportedBy")}</dt>
              <dd>
                {i.reported_by} · {formatDateTime(i.reported_at, intl)}
              </dd>
              {i.investigator && (
                <>
                  <dt className="text-muted">{t("ohs.investigator")}</dt>
                  <dd>{i.investigator}</dd>
                </>
              )}
              {i.dismiss_reason && (
                <>
                  <dt className="text-muted">{t("ohs.dismissReason")}</dt>
                  <dd>{i.dismiss_reason}</dd>
                </>
              )}
            </dl>
            <h2 className="mt-3 text-sm font-semibold">{t("ohs.description")}</h2>
            <p className="whitespace-pre-line text-sm">{i.description}</p>
            {i.immediate_measures && (
              <>
                <h2 className="mt-3 text-sm font-semibold">{t("ohs.immediateMeasures")}</h2>
                <p className="whitespace-pre-line text-sm">{i.immediate_measures}</p>
              </>
            )}
          </section>

          <section aria-labelledby="victims" className="card p-4">
            <h2 id="victims" className="mb-2 text-lg font-semibold">
              {t("ohs.victims")}
            </h2>
            {!i.medical && i.victims.length > 0 && <p className="mb-2 text-xs text-muted">{t("ohs.medicalMasked")}</p>}
            {i.victims.length === 0 ? (
              <p className="text-sm text-muted">{t("ohs.none")}</p>
            ) : (
              <ul className="divide-y divide-line text-sm">
                {i.victims.map((v) => (
                  <li key={v.id} className="flex flex-wrap items-center gap-3 py-1.5">
                    <span className="font-medium">{v.name}</span>
                    {i.medical && (
                      <>
                        <span>{[v.injury, v.body_part].filter(Boolean).join(" — ")}</span>
                        <span>{t("ohs.lostDaysN", { n: v.lost_days ?? 0 })}</span>
                        {v.sick_leave_from && (
                          <span className="text-muted">
                            {formatDate(v.sick_leave_from, intl)} → {formatDate(v.sick_leave_to, intl)}
                          </span>
                        )}
                        {mine.rights.medical && i.status !== "dismissed" && (
                          <SubmitForm action={updateVictim} label={t("ohs.extendLeave")} tone="secondary">
                            <input type="hidden" name="id" value={v.id} />
                            <Field name="sick_leave_to" label={t("ohs.sickLeaveTo")} type="date" />
                            <Field name="lost_days" label={t("ohs.lostDays")} type="number" min={0} className="w-28" />
                          </SubmitForm>
                        )}
                      </>
                    )}
                  </li>
                ))}
              </ul>
            )}
            {can("victim") && (
              <div className="mt-3">
                <SubmitForm action={incidentStep} label={t("ohs.addVictim")} tone="secondary">
                  {hidden("victim")}
                  <Select name="employee_id" label={t("ohs.employee")} placeholder="" options={empOptions} />
                  <Field name="external_name" label={t("ohs.externalName")} hint={t("ohs.externalHint")} />
                  <Field name="injury" label={t("ohs.injury")} />
                  <Field name="body_part" label={t("ohs.bodyPart")} />
                  <Field name="sick_leave_from" label={t("ohs.sickLeaveFrom")} type="date" />
                  <Field name="sick_leave_to" label={t("ohs.sickLeaveTo")} type="date" />
                  <Field name="lost_days" label={t("ohs.lostDays")} type="number" min={0} className="w-28" />
                </SubmitForm>
              </div>
            )}
          </section>

          <section aria-labelledby="witnesses" className="card p-4">
            <h2 id="witnesses" className="mb-2 text-lg font-semibold">
              {t("ohs.witnesses")}
            </h2>
            {i.witnesses.length === 0 ? (
              <p className="text-sm text-muted">{t("ohs.none")}</p>
            ) : (
              <ul className="divide-y divide-line text-sm">
                {i.witnesses.map((w) => (
                  <li key={w.id} className="py-1.5">
                    <span className="font-medium">{w.name}</span>{" "}
                    {w.contact && <span className="text-muted">{w.contact}</span>}
                    {w.statement && <p className="whitespace-pre-line">{w.statement}</p>}
                  </li>
                ))}
              </ul>
            )}
            {can("witness") && (
              <div className="mt-3">
                <SubmitForm action={incidentStep} label={t("ohs.addWitness")} tone="secondary">
                  {hidden("witness")}
                  <Field name="name" label={t("ohs.name")} required />
                  <Field name="contact" label={t("ohs.contact")} />
                  <TextArea name="statement" label={t("ohs.statement")} className="w-full" />
                </SubmitForm>
              </div>
            )}
          </section>

          {(i.status !== "reported" || i.causes.length > 0 || i.findings) && (
            <section aria-labelledby="investigation" className="card p-4">
              <h2 id="investigation" className="mb-2 text-lg font-semibold">
                {t("ohs.investigation")}
              </h2>
              <h3 className="text-sm font-semibold">{t("ohs.causeTree")}</h3>
              {i.causes.length === 0 ? (
                <p className="text-sm text-muted">{t("ohs.noCause")}</p>
              ) : (
                <div className="text-sm">
                  <Tree causes={i.causes} parent={null} depth={0} />
                </div>
              )}
              {can("investigation") && (
                <div className="mt-2 flex flex-wrap gap-3">
                  <SubmitForm action={saveCause} label={t("ohs.addCause")} tone="secondary">
                    <input type="hidden" name="id" value={i.id} />
                    <input type="hidden" name="causes" value={JSON.stringify(i.causes)} />
                    <Field name="label" label={t("ohs.cause")} required className="w-72" />
                    <Select
                      name="parent"
                      label={t("ohs.causeOf")}
                      placeholder={t("ohs.rootCause")}
                      options={i.causes.map((c) => ({ value: c.id, label: `${c.id} ${c.label}` }))}
                    />
                  </SubmitForm>
                  {i.causes.length > 0 && (
                    <SubmitForm action={saveCause} label={t("ohs.removeCause")} tone="secondary">
                      <input type="hidden" name="id" value={i.id} />
                      <input type="hidden" name="causes" value={JSON.stringify(i.causes)} />
                      <Select
                        name="remove"
                        label={t("ohs.cause")}
                        required
                        placeholder=""
                        options={i.causes.map((c) => ({ value: c.id, label: `${c.id} ${c.label}` }))}
                      />
                    </SubmitForm>
                  )}
                </div>
              )}
              <h3 className="mt-3 text-sm font-semibold">{t("ohs.findings")}</h3>
              {can("investigation") ? (
                <SubmitForm action={incidentStep} label={t("ohs.save")} tone="secondary" inline>
                  {hidden("investigation")}
                  <TextArea
                    name="findings"
                    label={t("ohs.findings")}
                    defaultValue={i.findings}
                    className="w-full"
                    required
                  />
                </SubmitForm>
              ) : (
                <p className="whitespace-pre-line text-sm">{i.findings || "—"}</p>
              )}
            </section>
          )}

          <section aria-labelledby="files" className="card p-4">
            <h2 id="files" className="mb-2 text-lg font-semibold">
              {t("ohs.files.heading")}
            </h2>
            {i.attachments.length === 0 && !i.can_attach && <p className="text-sm text-muted">{t("ohs.none")}</p>}
            <Files
              kind="incidents"
              targetId={i.id}
              files={i.attachments}
              canAdd={i.can_attach}
              canRemove={i.can_attach}
              medical={mine.rights.medical}
            />
          </section>

          <section aria-labelledby="actions" className="card p-4">
            <h2 id="actions" className="mb-2 text-lg font-semibold">
              {t("ohs.tabs.actions")}
            </h2>
            {i.actions.length === 0 ? (
              <p className="text-sm text-muted">{t("ohs.none")}</p>
            ) : (
              <ul className="divide-y divide-line text-sm">
                {i.actions.map((a) => (
                  <li key={a.id} className="flex flex-wrap items-center gap-3 py-1.5">
                    <Badge tone={ACTION_TONE[a.status] ?? "neutral"}>{t(`ohs.actionStatus.${a.status}`)}</Badge>
                    <span className="font-medium">{a.title}</span>
                    <span className="text-muted">{t(`ohs.actionKind.${a.kind}`)}</span>
                    {a.owner && <span>{a.owner}</span>}
                    <span className={a.overdue ? "text-danger-text" : "text-muted"}>{formatDate(a.due_on, intl)}</span>
                  </li>
                ))}
              </ul>
            )}
            {can("action") && (
              <div className="mt-3">
                <SubmitForm action={incidentStep} label={t("ohs.addAction")} tone="secondary">
                  {hidden("action")}
                  <Field name="title" label={t("ohs.action")} required className="w-72" />
                  <Select
                    name="kind"
                    label={t("ohs.kind")}
                    options={["corrective", "preventive"].map((x) => ({ value: x, label: t(`ohs.actionKind.${x}`) }))}
                  />
                  <Field name="due_on" label={t("ohs.dueOn")} type="date" min={today()} />
                  <Select name="owner_employee_id" label={t("ohs.owner")} placeholder="" options={empOptions} />
                </SubmitForm>
              </div>
            )}
          </section>
        </div>

        <aside className="flex h-fit flex-col gap-3">
          {i.declarable && (
            <section className="card p-4 text-sm">
              <h2 className="mb-1 font-semibold">{t("ohs.declaration")}</h2>
              {i.declared_on ? (
                <p>
                  <Badge tone="success">{t("ohs.declared")}</Badge> {formatDate(i.declared_on, intl)} —{" "}
                  {i.declaration_ref}
                </p>
              ) : (
                <p className={i.declaration_late ? "text-danger-text" : ""}>
                  {t("ohs.declareBefore")} {formatDateTime(i.declaration_due, intl)}
                </p>
              )}
              {can("declare") && (
                <div className="mt-2">
                  <SubmitForm action={incidentStep} label={t("ohs.declare")}>
                    {hidden("declare")}
                    <Field name="declared_on" label={t("ohs.declaredOn")} type="date" required defaultValue={today()} />
                    <Field name="reference" label={t("ohs.declarationRef")} required />
                  </SubmitForm>
                </div>
              )}
            </section>
          )}
          <section className="card flex flex-col gap-2 p-4">
            {can("investigate") && (
              <SubmitForm action={incidentStep} label={t("ohs.startInvestigation")}>
                {hidden("investigate")}
              </SubmitForm>
            )}
            {can("close") && (
              <SubmitForm action={incidentStep} label={t("ohs.close")}>
                {hidden("close")}
              </SubmitForm>
            )}
            {can("dismiss") && (
              <SubmitForm action={incidentStep} label={t("ohs.dismiss")} tone="secondary">
                {hidden("dismiss")}
                <Field name="reason" label={t("ohs.dismissReason")} required />
              </SubmitForm>
            )}
            {i.allowed_actions.length === 0 && <p className="text-sm text-muted">{t("ohs.noAction")}</p>}
          </section>
        </aside>
      </div>
    </>
  );
}
