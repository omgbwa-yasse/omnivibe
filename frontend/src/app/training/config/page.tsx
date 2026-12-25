import type { Metadata } from "next";
import { DialogSlot } from "@/components/dialog-slot";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { catalog, config, jobs, me, qtypes } from "@/lib/training";

import { importHistory, installDefaults, saveQType, saveSetting } from "../actions";
import { TrainingTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.config") };
}

/** Configuration (docs/03): checks C01–C07, defaults, parameters P01–P17, qualification types, history import. */
export default async function ConfigPage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let cfg, mine, types, jobList, cat;
  try {
    [cfg, mine, types, jobList, cat] = await Promise.all([
      config(entity.id),
      me(entity.id),
      qtypes(entity.id),
      jobs(entity.id),
      catalog(entity.id).catch(() => null),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const courses = (cat?.courses ?? []).map((c) => ({ value: c.id, label: c.name }));
  const jobOptions = jobList.map((j) => ({ value: j.id, label: j.name }));
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.config") }]}
      />
      <TrainingTabs current="/training/config" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <section aria-labelledby="checks" className="card p-4">
          <h2 id="checks" className="mb-2 text-lg font-semibold">
            {t("training.checks")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {cfg.checks.map((c) => (
              <li key={c.code} className="flex flex-wrap items-center gap-2 py-1.5">
                <Badge tone={c.ok ? "success" : c.blocking ? "danger" : "warning"}>{c.code}</Badge>
                <span className="font-medium">{c.label}</span>
                {!c.ok && <span className="text-muted">{c.message}</span>}
                {!c.ok && c.fix && (
                  <Link className="ml-auto text-brand underline" href={c.fix}>
                    {t("training.fix")}
                  </Link>
                )}
              </li>
            ))}
          </ul>
          {cfg.admin && (
            <div className="mt-3">
              <SubmitForm action={installDefaults} label={t("training.installDefaults")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
              </SubmitForm>
            </div>
          )}
          <p className="mt-2 text-sm text-muted">
            {t("training.nextNumbers", { session: cfg.next_session, certificate: cfg.next_certificate })}
          </p>
        </section>

        {cfg.admin && (
          <section aria-labelledby="settings" className="card p-4">
            <h2 id="settings" className="mb-2 text-lg font-semibold">
              {t("training.parameters")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {cfg.settings.map((p) => (
                <li key={p.key} className="py-1.5">
                  <DialogSlot label={"Modifier"} icon={false} tone="secondary">
                    <SubmitForm action={saveSetting} label={t("training.save")} tone="secondary">
                      <input type="hidden" name="entity_id" value={entity.id} />
                      <input type="hidden" name="key" value={p.key} />
                      <input type="hidden" name="type" value={p.type} />
                      <span className="w-12 font-mono text-xs text-muted">{p.code}</span>
                      {p.type === "boolean" ? (
                        <label className="flex w-96 items-center gap-2">
                          <input type="checkbox" name="value" defaultChecked={Boolean(p.value)} /> {p.label}
                        </label>
                      ) : (
                        <Field
                          name="value"
                          label={p.label}
                          className="w-96"
                          defaultValue={String(p.value ?? "")}
                          id={`set-${p.code}`}
                        />
                      )}
                    </SubmitForm>
                  </DialogSlot>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section aria-labelledby="qtypes" className="card p-4">
          <h2 id="qtypes" className="mb-2 text-lg font-semibold">
            {t("training.qualificationTypes")}
          </h2>
          <p className="mb-2 text-sm text-muted">{t("training.qtypeHint")}</p>
          <ul className="divide-y divide-line text-sm">
            {types.map((q) => (
              <li key={q.id} className="py-2">
                <DialogSlot label={"Modifier"} icon={false} tone="secondary">
                  <SubmitForm action={saveQType} label={t("training.save")} tone="secondary">
                    <input type="hidden" name="entity_id" value={entity.id} />
                    <input type="hidden" name="id" value={q.id} />
                    <span className="w-48 font-medium">
                      {q.name} {q.verify && <Badge tone="warning">{t("training.verify")}</Badge>}
                    </span>
                    <Field
                      name="validity_months"
                      label={t("training.validityMonths")}
                      className="w-24"
                      defaultValue={q.validity_months ?? ""}
                      id={`v-${q.id}`}
                    />
                    <Field
                      name="notice_days"
                      label={t("training.noticeDays")}
                      className="w-24"
                      defaultValue={q.notice_days ?? ""}
                      id={`n-${q.id}`}
                    />
                    <Select
                      name="recycling_course_id"
                      id={`r-${q.id}`}
                      label={t("training.recyclingCourse")}
                      placeholder=""
                      defaultValue={q.recycling_course_id ?? ""}
                      options={courses}
                    />
                    <Select
                      name="job_ids"
                      id={`j-${q.id}`}
                      label={t("training.requiredForJobs")}
                      multiple
                      defaultValue={q.job_ids}
                      options={jobOptions}
                    />
                    <label className="flex items-center gap-1">
                      <input type="checkbox" name="blocking" defaultChecked={q.blocking} /> {t("training.blocking")}
                    </label>
                    <label className="flex items-center gap-1">
                      <input type="checkbox" name="is_active" defaultChecked={q.is_active} /> {t("training.active")}
                    </label>
                    {q.verify && (
                      <label className="flex items-center gap-1">
                        <input type="checkbox" name="confirm" /> {t("training.confirmValue")}
                      </label>
                    )}
                  </SubmitForm>
                </DialogSlot>
              </li>
            ))}
          </ul>
          {cfg.reference && (
            <div className="mt-3">
              <SubmitForm action={saveQType} label={t("training.add")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <input type="hidden" name="is_active" value="on" />
                <Field name="code" label={t("training.code")} required className="w-28" />
                <Field name="name" label={t("training.name")} required className="w-56" />
                <Field name="validity_months" label={t("training.validityMonths")} className="w-24" />
              </SubmitForm>
            </div>
          )}
        </section>

        {mine.rights.manage && (
          <section aria-labelledby="history" className="card p-4">
            <h2 id="history" className="mb-2 text-lg font-semibold">
              {t("training.historyImport")}
            </h2>
            <p className="mb-2 text-sm text-muted">{t("training.historyHint")}</p>
            <SubmitForm action={importHistory} label={t("training.import")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Field name="file" label={t("training.csvFile")} type="file" accept=".csv,text/csv" required />
              <label className="flex items-center gap-1 text-sm">
                <input type="checkbox" name="dry_run" defaultChecked /> {t("training.dryRun")}
              </label>
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
