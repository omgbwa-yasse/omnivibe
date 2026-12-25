import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { flowSteps } from "@/lib/flows";
import { getT } from "@/i18n/server";
import { formatDateTime } from "@/lib/labels";
import {
  NATURES,
  RISKS,
  RISK_TONE,
  breach,
  privacyRefs,
  processings,
  type BreachDetail,
  type PrivacyRefs,
  type ProcessingRow,
} from "@/lib/privacy";

import { PrivacyForm } from "../../forms";
import { PrivacyTabs } from "../../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("privacy.breach") };
}

/** F09–F10 — one breach: assessment, notification of the authority (deadline P05) and of the persons, closing. */
export default async function BreachPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let b: BreachDetail;
  let refs: PrivacyRefs;
  let procs: ProcessingRow[] = [];
  try {
    b = await breach(id);
    refs = await privacyRefs(b.entity_id);
    if (b.allowed_actions.includes("assess")) procs = (await processings(b.entity_id)).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const can = (a: string) => b.allowed_actions.includes(a) && b.status !== "closed";
  const cats = new Set(b.categories.map((c) => String(c.id)));
  const procIds = new Set(b.processings.map((p) => p.id));
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("privacy.title"), href: "/privacy" },
          { label: t("privacy.tabs.breaches"), href: "/privacy/breaches" },
          { label: b.number },
        ]}
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("common.statusBar")}
          current={String(b.status)}
          steps={flowSteps("breach", String(b.status), (v) => t(`privacy.breachStatus.${v}`))}
        />
      </div>
      <PrivacyTabs current="breaches" handle={refs.rights.handle || refs.rights.manage} manage={refs.rights.manage} />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        <section className="flex flex-col gap-4">
          <div className="card flex flex-col gap-3 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="flex-1 text-lg font-semibold">
                {b.number} · {b.title}
              </h1>
              <Badge tone={RISK_TONE[b.risk]}>{t(`privacy.risk.${b.risk}`)}</Badge>
            </div>
            <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-muted">{t("privacy.form.discoveredAt")}</dt>
                <dd>
                  {formatDateTime(b.discovered_at, intl)}
                  {b.declared_by && ` · ${b.declared_by}`}
                </dd>
              </div>
              <div>
                <dt className="text-muted">{t("privacy.notifyDeadline")}</dt>
                <dd className={b.deadline_passed ? "text-danger" : ""}>{formatDateTime(b.notify_deadline, intl)}</dd>
              </div>
              <div className="sm:col-span-2">
                <dt className="text-muted">{t("privacy.form.whatHappened")}</dt>
                <dd className="whitespace-pre-line">{b.description}</dd>
              </div>
              {b.nature.length > 0 && (
                <div>
                  <dt className="text-muted">{t("privacy.form.nature")}</dt>
                  <dd>{b.nature.map((n) => t(`privacy.nature.${n}`)).join(", ")}</dd>
                </div>
              )}
              {b.subjects_count != null && (
                <div>
                  <dt className="text-muted">{t("privacy.form.subjectsCount")}</dt>
                  <dd>{b.subjects_count}</dd>
                </div>
              )}
              {b.categories.length > 0 && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.form.categories")}</dt>
                  <dd>{b.categories.map((c) => c.label).join(", ")}</dd>
                </div>
              )}
              {b.consequences && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.form.consequences")}</dt>
                  <dd className="whitespace-pre-line">{b.consequences}</dd>
                </div>
              )}
              {b.measures && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.form.measures")}</dt>
                  <dd className="whitespace-pre-line">{b.measures}</dd>
                </div>
              )}
              {b.authority_notified_at && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.authorityNotified")}</dt>
                  <dd>
                    {formatDateTime(b.authority_notified_at, intl)}
                    {b.authority_reference && ` · ${b.authority_reference}`}
                    {b.late_reason && ` · ${b.late_reason}`}
                  </dd>
                </div>
              )}
              {(b.subjects_notified_at || b.subjects_exemption) && (
                <div className="sm:col-span-2">
                  <dt className="text-muted">{t("privacy.subjectsInformed")}</dt>
                  <dd>
                    {b.subjects_notified_at ? formatDateTime(b.subjects_notified_at, intl) : b.subjects_exemption}
                  </dd>
                </div>
              )}
            </dl>
            {can("close") && b.status === "assessed" && (
              <PrivacyForm
                path={`breaches/${b.id}/close`}
                label={t("privacy.close")}
                inline
                confirm={t("privacy.confirm")}
              />
            )}
          </div>

          <div className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">{t("privacy.notes")}</h2>
            {b.notes.length === 0 ? (
              <p className="text-sm text-muted">{t("privacy.noNote")}</p>
            ) : (
              <ul className="flex flex-col gap-2 text-sm">
                {b.notes.map((n) => (
                  <li key={n.id} className={n.automatic ? "text-muted" : ""}>
                    <span className="text-muted">
                      {formatDateTime(n.at, intl)} · {n.author ?? "—"} —{" "}
                    </span>
                    {n.text}
                  </li>
                ))}
              </ul>
            )}
            {can("note") && (
              <PrivacyForm path={`breaches/${b.id}/notes`} label={t("privacy.addNote")} inline>
                <input
                  name="text"
                  aria-label={t("privacy.note")}
                  placeholder={t("privacy.note")}
                  className="input h-9 min-w-64 flex-1"
                />
              </PrivacyForm>
            )}
          </div>
        </section>

        <aside className="flex flex-col gap-4">
          {can("assess") && (
            <div className="card p-4">
              <h2 className="mb-2 font-semibold">{t("privacy.assess")}</h2>
              <PrivacyForm path={`breaches/${b.id}/assess`} label={t("privacy.save")}>
                <Select
                  id="ab-risk"
                  name="risk"
                  required
                  defaultValue={b.risk === "unassessed" ? undefined : b.risk}
                  label={t("privacy.form.risk")}
                  placeholder="—"
                  options={RISKS.map((r) => ({ value: r, label: t(`privacy.risk.${r}`) }))}
                />
                <Select
                  id="ab-nature"
                  name="nature"
                  multiple
                  defaultValue={b.nature}
                  label={t("privacy.form.nature")}
                  options={NATURES.map((n) => ({ value: n, label: t(`privacy.nature.${n}`) }))}
                />
                <Select
                  id="ab-cats"
                  name="category_ids"
                  multiple
                  defaultValue={[...cats]}
                  label={t("privacy.form.categories")}
                  hint={t("privacy.form.multiHint")}
                  options={refs.categories.map((c) => ({ value: c.id, label: c.label }))}
                />
                <Select
                  id="ab-procs"
                  name="processing_ids"
                  multiple
                  defaultValue={[...procIds]}
                  label={t("privacy.form.processings")}
                  options={procs.map((p) => ({ value: p.id, label: `${p.number} · ${p.name}` }))}
                />
                <Field
                  id="ab-count"
                  name="subjects_count"
                  type="number"
                  min={0}
                  defaultValue={b.subjects_count ?? undefined}
                  label={t("privacy.form.subjectsCount")}
                />
                <TextArea
                  id="ab-cons"
                  name="consequences"
                  rows={2}
                  defaultValue={b.consequences}
                  label={t("privacy.form.consequences")}
                />
                <TextArea
                  id="ab-meas"
                  name="measures"
                  rows={2}
                  defaultValue={b.measures}
                  label={t("privacy.form.measures")}
                />
              </PrivacyForm>
            </div>
          )}
          {can("authority") && b.status === "assessed" && b.risk !== "none" && !b.authority_notified_at && (
            <div className="card p-4">
              <h2 className="mb-2 font-semibold">{t("privacy.notifyAuthority", { name: refs.authority || "—" })}</h2>
              <PrivacyForm path={`breaches/${b.id}/authority`} label={t("privacy.save")}>
                <Field id="au-at" name="notified_at" type="datetime-local" label={t("privacy.form.notifiedAt")} />
                <Field id="au-ref" name="reference" label={t("privacy.form.reference")} />
                {b.deadline_passed && (
                  <Field id="au-late" name="late_reason" required label={t("privacy.form.lateReason")} />
                )}
              </PrivacyForm>
            </div>
          )}
          {can("subjects") && b.risk === "high" && !b.subjects_notified_at && !b.subjects_exemption && (
            <div className="card p-4">
              <h2 className="mb-2 font-semibold">{t("privacy.informSubjects")}</h2>
              <PrivacyForm path={`breaches/${b.id}/subjects`} label={t("privacy.save")}>
                <Field id="su-at" name="notified_at" type="datetime-local" label={t("privacy.form.notifiedAt")} />
                <Field
                  id="su-ex"
                  name="exemption"
                  label={t("privacy.form.exemption")}
                  hint={t("privacy.form.exemptionHint")}
                />
              </PrivacyForm>
            </div>
          )}
        </aside>
      </div>
    </>
  );
}
