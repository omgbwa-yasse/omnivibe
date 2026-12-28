import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { assessments, catalog, employeeTraining, jobs, matrix, me, QUALIFICATION_TONE, skills } from "@/lib/training";

import {
  addDevAction,
  assess,
  createSkill,
  decideAssessment,
  importSkills,
  needsFromGaps,
  setDevAction,
  setRequirement,
} from "../actions";
import { TrainingTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.skills") };
}

const ACTION_KINDS = ["training", "mentoring", "assignment", "reading"];

/** F01–F05, F20 — skills, job profiles, polyvalence matrix, assessments, one employee's file. */
export default async function SkillsPage({ searchParams }: { searchParams: Promise<{ employee?: string }> }) {
  const { employee } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, mine, mx, pending, jobList, file, cat;
  try {
    [data, mine, mx, pending, jobList, file, cat] = await Promise.all([
      skills(entity.id),
      me(entity.id),
      matrix(entity.id),
      assessments(entity.id),
      jobs(entity.id),
      employee ? employeeTraining(employee) : Promise.resolve(null),
      catalog(entity.id).catch(() => null),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const levels = data.scales[0]?.levels ?? [];
  const levelOptions = levels.map((l) => ({ value: l.rank, label: `${l.rank} ${l.name}` }));
  const skillOptions = data.skills
    .filter((s) => s.is_active)
    .map((s) => ({ value: s.id, label: `${s.family} · ${s.name}` }));
  const cell = (c: { level: number; required: number | null; gap: number; critical: boolean } | undefined) => {
    if (!c) return "";
    const tone =
      c.gap > 0 ? (c.critical ? "bg-danger-subtle" : "bg-warning-subtle") : c.required ? "bg-success-subtle" : "";
    return tone;
  };
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.skills") }]}
      />
      <TrainingTabs current="/training/skills" rights={mine.rights} />
      <div className="space-y-4 p-4">
        {file && (
          <section aria-labelledby="file" className="card space-y-3 p-4">
            <h2 id="file" className="text-lg font-semibold">
              {file.name} ({file.number}) {file.job ? `— ${file.job}` : ""}
            </h2>
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <h3 className="mb-1 font-semibold">{t("training.skillsAndGaps")}</h3>
                <ul className="divide-y divide-line text-sm">
                  {file.gaps.skills.map((g) => (
                    <li key={g.skill_id} className="flex gap-2 py-1">
                      {g.skill}
                      <span className="ml-auto tabular-nums">
                        {g.held} / {g.required}
                      </span>
                      {g.gap > 0 && <Badge tone={g.critical ? "danger" : "warning"}>−{g.gap}</Badge>}
                    </li>
                  ))}
                  {file.skills
                    .filter((x) => !file.gaps.skills.some((g) => g.skill_id === x.skill_id))
                    .map((x) => (
                      <li key={x.skill_id} className="flex gap-2 py-1">
                        {x.skill} <span className="ml-auto tabular-nums">{x.level}</span>
                      </li>
                    ))}
                </ul>
                {file.can_assess && (
                  <SubmitForm action={assess} label={t("training.assess")}>
                    <input type="hidden" name="entity_id" value={entity.id} />
                    <input type="hidden" name="employee_id" value={file.id} />
                    <Select
                      name="skill_id"
                      label={t("training.skill")}
                      required
                      placeholder=""
                      options={skillOptions}
                    />
                    <Select name="level" label={t("training.level")} required placeholder="" options={levelOptions} />
                    <Field name="comment" label={t("training.comment")} className="w-48" />
                  </SubmitForm>
                )}
              </div>
              <div>
                <h3 className="mb-1 font-semibold">{t("training.tabs.qualifications")}</h3>
                <ul className="divide-y divide-line text-sm">
                  {file.qualifications.map((q) => (
                    <li key={q.id} className="flex gap-2 py-1">
                      {q.name}
                      <Badge tone={QUALIFICATION_TONE[q.status] ?? "neutral"}>
                        {t(`training.qstatus.${q.status}`)}
                      </Badge>
                      <span className="ml-auto text-muted">
                        {q.expires_on ? formatDate(q.expires_on, intl) : t("training.permanent")}
                      </span>
                    </li>
                  ))}
                </ul>
                <h3 className="mt-3 mb-1 font-semibold">{t("training.history")}</h3>
                <ul className="text-sm">
                  {file.history.map((h, i) => (
                    <li key={i}>
                      {String(h.course)} · {formatDate(String(h.starts_on), intl)} ·{" "}
                      {t(`training.enrollment.${h.status}`)}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
            <h3 className="font-semibold">{t("training.developmentPlans")}</h3>
            {file.plans.map((p) => (
              <div key={p.id} className="space-y-1">
                <p className="font-medium">{p.title}</p>
                <ul className="text-sm">
                  {p.actions.map((a) => (
                    <li key={a.id} className="flex flex-wrap items-end gap-2">
                      {a.label} — {t(`training.actionKinds.${a.kind}`)} · {t(`training.actionStatus.${a.status}`)}
                      {file.can_assess && a.status === "todo" && (
                        <SubmitForm action={setDevAction} label={t("training.markDone")} tone="secondary">
                          <input type="hidden" name="id" value={a.id} />
                          <input type="hidden" name="status" value="done" />
                        </SubmitForm>
                      )}
                    </li>
                  ))}
                </ul>
                {file.can_assess && (
                  <SubmitForm action={addDevAction} label={t("training.add")}>
                    <input type="hidden" name="id" value={p.id} />
                    <Select
                      name="kind"
                      label={t("training.kind")}
                      options={ACTION_KINDS.map((k) => ({ value: k, label: t(`training.actionKinds.${k}`) }))}
                    />
                    <Field name="label" label={t("training.label")} required className="w-64" />
                    <Select
                      name="course_id"
                      label={t("training.course")}
                      placeholder=""
                      options={(cat?.courses ?? [])
                        .filter((c) => c.is_active)
                        .map((c) => ({ value: c.id, label: c.name }))}
                    />
                    <Field name="due_on" label={t("training.dueOn")} type="date" />
                  </SubmitForm>
                )}
              </div>
            ))}
          </section>
        )}

        {pending.length > 0 && (
          <section aria-labelledby="pending" className="card p-4">
            <h2 id="pending" className="mb-2 text-lg font-semibold">
              {t("training.toValidate")}
            </h2>
            <ul className="divide-y divide-line text-sm">
              {pending.map((a) => (
                <li key={a.id} className="flex flex-wrap items-end gap-3 py-2">
                  <span className="font-medium">{a.employee}</span>
                  <span>
                    {a.skill} → {a.level}
                  </span>
                  <Badge tone="info">{t(`training.sources.${a.source}`)}</Badge>
                  <span className="ml-auto flex gap-2">
                    <SubmitForm action={decideAssessment} label={t("training.approve")}>
                      <input type="hidden" name="id" value={a.id} />
                      <input type="hidden" name="approve" value="1" />
                      <Select name="level" label={t("training.level")} defaultValue={a.level} options={levelOptions} />
                    </SubmitForm>
                    <SubmitForm action={decideAssessment} label={t("training.reject")} tone="secondary">
                      <input type="hidden" name="id" value={a.id} />
                      <input type="hidden" name="approve" value="0" />
                    </SubmitForm>
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section aria-labelledby="matrix" className="card p-4">
          <div className="mb-2 flex flex-wrap items-end gap-3">
            <h2 id="matrix" className="text-lg font-semibold">
              {t("training.matrix")}
            </h2>
            {mine.rights.manage && (
              <SubmitForm action={needsFromGaps} label={t("training.needsFromGaps")} tone="secondary">
                <input type="hidden" name="entity_id" value={entity.id} />
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" name="critical_only" defaultChecked /> {t("training.criticalOnly")}
                </label>
              </SubmitForm>
            )}
          </div>
          {mx.rows.length === 0 || mx.skills.length === 0 ? (
            <p className="text-sm text-muted">{t("training.matrixEmpty")}</p>
          ) : (
            <div className="overflow-x-auto">
              <table data-keep className="text-sm">
                <thead className="text-left text-muted">
                  <tr>
                    <th className="p-1.5">{t("training.employee")}</th>
                    {mx.skills.map((s) => (
                      <th key={s.id} className="p-1.5 text-xs">
                        {s.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {mx.rows.map((r) => (
                    <tr key={r.employee_id}>
                      <td className="p-1.5">
                        <Link className="text-brand underline" href={`/training/skills?employee=${r.employee_id}`}>
                          {r.name}
                        </Link>{" "}
                        <span className="text-xs text-muted">{r.job}</span>
                      </td>
                      {mx.skills.map((s) => {
                        const c = r.cells[s.id];
                        return (
                          <td key={s.id} className={`p-1.5 text-center tabular-nums ${cell(c)}`}>
                            {c?.level || ""}
                            {c?.required ? <span className="text-xs text-muted">/{c.required}</span> : null}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section aria-labelledby="jobs" className="card p-4">
          <h2 id="jobs" className="mb-2 text-lg font-semibold">
            {t("training.jobProfiles")}
          </h2>
          <ul className="mb-3 divide-y divide-line text-sm">
            {jobList.map((j) => (
              <li key={j.id} className="py-1.5">
                <span className="font-medium">{j.name}</span> :{" "}
                {j.requirements.map((r) => `${r.skill} ${r.level}${r.critical ? " ⚠" : ""}`).join(", ") || "—"}
                {j.qualifications.length > 0 && <span className="text-muted"> · {j.qualifications.join(", ")}</span>}
              </li>
            ))}
          </ul>
          {mine.rights.manage && (
            <SubmitForm action={setRequirement} label={t("training.save")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="job_id"
                label={t("training.job")}
                required
                placeholder=""
                options={jobList.map((j) => ({ value: j.id, label: j.name }))}
              />
              <Select name="skill_id" label={t("training.skill")} required placeholder="" options={skillOptions} />
              <Select
                name="level"
                label={t("training.requiredLevel")}
                placeholder={t("training.removeRequirement")}
                options={levelOptions}
              />
              <label className="flex items-center gap-1 text-sm">
                <input type="checkbox" name="critical" /> {t("training.critical")}
              </label>
            </SubmitForm>
          )}
        </section>

        <section aria-labelledby="ref" className="card p-4">
          <h2 id="ref" className="mb-2 text-lg font-semibold">
            {t("training.skillReference")}
          </h2>
          <ul className="mb-3 columns-1 text-sm md:columns-3">
            {data.skills.map((s) => (
              <li key={s.id} className={s.is_active ? "" : "opacity-60"}>
                <span className="font-mono text-xs">{s.code}</span> {s.name}{" "}
                <span className="text-muted">· {s.family}</span>
              </li>
            ))}
          </ul>
          {mine.rights.reference && (
            <div className="space-y-3">
              <SubmitForm action={createSkill} label={t("training.add")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Field name="code" label={t("training.code")} required className="w-28" />
                <Field name="name" label={t("training.name")} required className="w-56" />
                <Select
                  name="family_id"
                  label={t("training.family")}
                  required
                  options={data.families.map((f) => ({ value: f.id, label: f.name }))}
                />
                <Field name="external_uri" label={t("training.escoUri")} className="w-72" type="url" />
              </SubmitForm>
              <SubmitForm action={importSkills} label={t("training.import")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                <Field name="file" label={t("training.csvFile")} type="file" accept=".csv,text/csv" required />
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" name="dry_run" defaultChecked /> {t("training.dryRun")}
                </label>
              </SubmitForm>
              <p className="text-xs text-muted">{t("training.skillImportHint")}</p>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
