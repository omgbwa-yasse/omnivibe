import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { formatDate } from "@/lib/labels";
import { type Course, catalog, me, qtypes, skills } from "@/lib/training";

import { addProvider, addTrainer, saveCourse, toggleCourse } from "../actions";
import { TrainingTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.catalog") };
}

const MODALITIES = ["onsite", "remote", "blended", "on_job"];

/** F06–F07 — catalogue of courses, providers and trainers. */
export default async function CatalogPage({ searchParams }: { searchParams: Promise<{ edit?: string }> }) {
  const { edit } = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let data, mine;
  try {
    [data, mine] = await Promise.all([catalog(entity.id), me(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [skillData, types, emps] = data.manage
    ? await Promise.all([
        skills(entity.id).catch(() => null),
        qtypes(entity.id).catch(() => []),
        listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
      ])
    : [null, [], { data: [] }];
  const current: Partial<Course> = data.courses.find((c) => c.id === edit) ?? {};
  const levels = skillData?.scales[0]?.levels ?? [];
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.catalog") }]}
      />
      <TrainingTabs current="/training/catalog" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <section aria-labelledby="courses" className="card p-4">
          <h2 id="courses" className="mb-2 text-lg font-semibold">
            {t("training.courses")}
          </h2>
          {data.courses.length === 0 ? (
            <p className="text-sm text-muted">{t("training.none")}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="p-1.5">{t("training.code")}</th>
                  <th className="p-1.5">{t("training.course")}</th>
                  <th className="p-1.5">{t("training.category")}</th>
                  <th className="p-1.5">{t("training.modality")}</th>
                  <th className="p-1.5 text-right">{t("training.hours")}</th>
                  <th className="p-1.5">{t("training.qualification")}</th>
                  <th className="p-1.5">{t("training.skillsTargeted")}</th>
                  {data.manage && <th className="p-1.5" />}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.courses.map((c) => (
                  <tr key={c.id} className={c.is_active ? "" : "opacity-60"}>
                    <td className="p-1.5 font-mono">{c.code}</td>
                    <td className="p-1.5">
                      <span className="font-medium">{c.name}</span>
                      {c.objectives && <p className="text-xs text-muted">{c.objectives}</p>}
                    </td>
                    <td className="p-1.5">{c.category ?? "—"}</td>
                    <td className="p-1.5">
                      {t(`training.modalities.${c.modality}`)} ·{" "}
                      {c.internal ? t("training.internal") : (c.provider ?? t("training.external"))}
                    </td>
                    <td className="p-1.5 text-right tabular-nums">{c.hours}</td>
                    <td className="p-1.5">{c.qualification_type ?? "—"}</td>
                    <td className="p-1.5">{c.skills.map((x) => `${x.skill} ${x.level}`).join(", ") || "—"}</td>
                    {data.manage && (
                      <td className="flex gap-2 p-1.5">
                        <a className="text-brand underline" href={`/training/catalog?edit=${c.id}#form`}>
                          {t("training.edit")}
                        </a>
                        <SubmitForm
                          action={toggleCourse}
                          label={c.is_active ? t("training.archive") : t("training.restore")}
                          tone="secondary"
                        >
                          <input type="hidden" name="id" value={c.id} />
                          <input type="hidden" name="active" value={c.is_active ? "0" : "1"} />
                        </SubmitForm>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {data.manage && (
          <>
            <section id="form" aria-labelledby="new" className="card p-4">
              <h2 id="new" className="mb-2 text-lg font-semibold">
                {current.id ? `${t("training.edit")} ${current.code}` : t("training.newCourse")}
              </h2>
              <SubmitForm action={saveCourse} label={t("training.save")}>
                <input type="hidden" name="entity_id" value={entity.id} />
                {current.id && <input type="hidden" name="id" value={current.id} />}
                {!current.id && <Field name="code" label={t("training.code")} required className="w-28" />}
                <Field name="name" label={t("training.name")} required className="w-72" defaultValue={current.name} />
                <Select
                  name="category_id"
                  label={t("training.category")}
                  placeholder=""
                  defaultValue={current.category_id ?? ""}
                  options={data.categories.map((c) => ({ value: c.id, label: c.name }))}
                />
                <Select
                  name="modality"
                  label={t("training.modality")}
                  defaultValue={current.modality ?? "onsite"}
                  options={MODALITIES.map((m) => ({ value: m, label: t(`training.modalities.${m}`) }))}
                />
                <Field
                  name="hours"
                  label={t("training.hours")}
                  className="w-20"
                  inputMode="decimal"
                  defaultValue={current.hours ?? "7"}
                />
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" name="internal" defaultChecked={current.internal ?? true} />{" "}
                  {t("training.internal")}
                </label>
                <Select
                  name="provider_id"
                  label={t("training.provider")}
                  placeholder=""
                  defaultValue={current.provider_id ?? ""}
                  options={data.providers.map((p) => ({ value: p.id, label: p.name }))}
                />
                <Field
                  name="cost_per_participant"
                  label={t("training.costPerParticipant")}
                  className="w-28"
                  inputMode="decimal"
                  defaultValue={current.cost_per_participant ?? "0"}
                />
                <Field
                  name="attendance_threshold"
                  label={t("training.threshold")}
                  className="w-24"
                  inputMode="numeric"
                  defaultValue={current.attendance_threshold ?? ""}
                />
                <Field
                  name="pass_mark"
                  label={t("training.passMark")}
                  className="w-24"
                  inputMode="decimal"
                  defaultValue={current.pass_mark ?? ""}
                />
                <Select
                  name="qualification_type_id"
                  label={t("training.deliversQualification")}
                  placeholder=""
                  defaultValue={current.qualification_type_id ?? ""}
                  options={types.filter((q) => q.is_active).map((q) => ({ value: q.id, label: q.name }))}
                />
                <Select
                  name="skill_id"
                  label={t("training.skillTargeted")}
                  placeholder=""
                  defaultValue={current.skills?.[0]?.skill_id ?? ""}
                  options={(skillData?.skills ?? []).map((x) => ({ value: x.id, label: x.name }))}
                />
                <Select
                  name="skill_level"
                  label={t("training.levelReached")}
                  placeholder=""
                  defaultValue={current.skills?.[0]?.level ?? ""}
                  options={levels.map((l) => ({ value: l.rank, label: `${l.rank} ${l.name}` }))}
                />
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" name="visible" defaultChecked={current.visible ?? true} />{" "}
                  {t("training.visibleToEmployees")}
                </label>
                <TextArea
                  name="objectives"
                  label={t("training.objectives")}
                  className="w-full"
                  defaultValue={current.objectives}
                />
                <Field
                  name="prerequisites"
                  label={t("training.prerequisites")}
                  className="w-96"
                  defaultValue={current.prerequisites}
                />
              </SubmitForm>
            </section>

            <div className="grid gap-4 md:grid-cols-2">
              <section aria-labelledby="prov" className="card p-4">
                <h2 id="prov" className="mb-2 text-lg font-semibold">
                  {t("training.providers")}
                </h2>
                <ul className="mb-3 divide-y divide-line text-sm">
                  {data.providers.map((p) => (
                    <li key={p.id} className="py-1.5">
                      <span className="font-medium">{p.name}</span>{" "}
                      {p.accreditation_number && (
                        <span className="text-muted">
                          {t("training.accreditation")} {p.accreditation_number}
                          {p.accreditation_until ? ` → ${formatDate(p.accreditation_until, intl)}` : ""}
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
                <SubmitForm action={addProvider} label={t("training.add")}>
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <Field name="code" label={t("training.code")} required className="w-24" />
                  <Field name="name" label={t("training.name")} required className="w-48" />
                  <Field name="contact" label={t("training.contact")} className="w-48" />
                  <Field name="accreditation_number" label={t("training.accreditation")} className="w-32" />
                  <Field name="accreditation_until" label={t("training.until")} type="date" />
                </SubmitForm>
              </section>
              <section aria-labelledby="trainers" className="card p-4">
                <h2 id="trainers" className="mb-2 text-lg font-semibold">
                  {t("training.trainers")}
                </h2>
                <ul className="mb-3 flex flex-wrap gap-2 text-sm">
                  {data.trainers.map((x) => (
                    <li key={x.id}>
                      <Badge tone={x.internal ? "brand" : "neutral"}>{x.label}</Badge>
                    </li>
                  ))}
                </ul>
                <SubmitForm action={addTrainer} label={t("training.add")}>
                  <input type="hidden" name="entity_id" value={entity.id} />
                  <Select
                    picker
                    name="employee_id"
                    label={t("training.internalTrainer")}
                    placeholder=""
                    options={emps.data.map((x) => ({ value: x.id, label: x.full_name }))}
                  />
                  <Field name="name" label={t("training.externalTrainer")} className="w-48" />
                  <Select
                    name="provider_id"
                    label={t("training.provider")}
                    placeholder=""
                    options={data.providers.map((p) => ({ value: p.id, label: p.name }))}
                  />
                </SubmitForm>
              </section>
            </div>
          </>
        )}
      </div>
    </>
  );
}
