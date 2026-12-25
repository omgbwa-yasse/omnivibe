import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { listEmployees } from "@/lib/hr";
import { catalog, me, NEED_TONE, needs, planDetail, plans } from "@/lib/training";

import { addPlanLine, createDevPlan, createPlan, decideNeed, planAction, requestNeed } from "../actions";
import { TrainingTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("training.tabs.plan") };
}

/** F11–F12, F20 — needs to decide, annual plan with budget, individual development plans. */
export default async function PlanPage({ searchParams }: { searchParams: Promise<{ id?: string }> }) {
  const { id } = await searchParams;
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let open, list, mine, cat, detail, emps;
  try {
    [open, list, mine, cat, detail, emps] = await Promise.all([
      needs(entity.id),
      plans(entity.id),
      me(entity.id),
      catalog(entity.id),
      id ? planDetail(id) : Promise.resolve(null),
      listEmployees({ entity: entity.id, limit: 500 }).catch(() => ({ data: [] })),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = mine.rights.manage;
  const courses = cat.courses.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.name }));
  const approved = open.filter((n) => n.status === "approved");
  return (
    <>
      <ControlPanel crumbs={[{ label: t("training.title"), href: "/training" }, { label: t("training.tabs.plan") }]} />
      <TrainingTabs current="/training/plan" rights={mine.rights} />
      <div className="space-y-4 p-4">
        <section aria-labelledby="needs" className="card p-4">
          <h2 id="needs" className="mb-2 text-lg font-semibold">
            {t("training.openNeeds")}
          </h2>
          {open.length === 0 ? (
            <p className="text-sm text-muted">{t("training.none")}</p>
          ) : (
            <ul className="divide-y divide-line text-sm">
              {open.map((n) => (
                <li key={n.id} className="flex flex-wrap items-end gap-3 py-2">
                  <span className="font-medium">{n.employee}</span>
                  <span>
                    {n.course ?? n.skill ?? n.qualification}
                    {n.target_level ? ` → ${n.target_level}` : ""}
                  </span>
                  <Badge tone="neutral">{t(`training.origins.${n.origin}`)}</Badge>
                  <Badge tone={NEED_TONE[n.status] ?? "neutral"}>{t(`training.needStatus.${n.status}`)}</Badge>
                  {n.reason && <span className="text-muted">{n.reason}</span>}
                  {(n.status === "requested" || (n.status === "manager_ok" && manage)) && (
                    <span className="ml-auto flex items-end gap-2">
                      <SubmitForm action={decideNeed} label={t("training.approve")}>
                        <input type="hidden" name="id" value={n.id} />
                        <input type="hidden" name="approve" value="1" />
                      </SubmitForm>
                      <SubmitForm action={decideNeed} label={t("training.reject")} tone="secondary">
                        <input type="hidden" name="id" value={n.id} />
                        <input type="hidden" name="approve" value="0" />
                        <Field name="note" label={t("training.reason")} required className="w-40" />
                      </SubmitForm>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          )}
          <h3 className="mt-4 mb-1 font-semibold">{t("training.newNeed")}</h3>
          <SubmitForm action={requestNeed} label={t("training.create")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <Select
              picker
              name="employee_id"
              label={t("training.employee")}
              required
              placeholder=""
              options={emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
            />
            <Select name="course_id" label={t("training.course")} required placeholder="" options={courses} />
            <Field name="reason" label={t("training.reason")} className="w-64" />
          </SubmitForm>
        </section>

        {manage && (
          <section aria-labelledby="plans" className="card p-4">
            <h2 id="plans" className="mb-2 text-lg font-semibold">
              {t("training.plans")}
            </h2>
            <div className="mb-3 flex flex-wrap gap-2">
              {list.map((p) => (
                <Link
                  key={p.id}
                  href={`/training/plan?id=${p.id}`}
                  className={`rounded-md px-3 py-1 text-sm ${p.id === id ? "bg-brand-subtle text-brand" : "border border-line"}`}
                >
                  {p.year} · {t(`training.planStatus.${p.status}`)}
                </Link>
              ))}
            </div>
            <SubmitForm action={createPlan} label={t("training.create")}>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Field
                name="year"
                label={t("training.year")}
                required
                className="w-24"
                inputMode="numeric"
                defaultValue={String(new Date().getFullYear() + 1)}
              />
              <Field name="budget" label={t("training.budget")} className="w-32" inputMode="decimal" />
            </SubmitForm>
            {detail && (
              <div className="mt-4 space-y-3">
                <div className="flex flex-wrap items-end gap-2">
                  <h3 className="font-semibold">
                    {t("training.plan")} {detail.year} — {t("training.budget")} {detail.budget}
                  </h3>
                  {(detail.status === "draft"
                    ? ["approve"]
                    : detail.status === "approved"
                      ? ["close", "copy"]
                      : ["copy"]
                  ).map((a) => (
                    <SubmitForm key={a} action={planAction} label={t(`training.planActions.${a}`)} tone="secondary">
                      <input type="hidden" name="id" value={detail.id} />
                      <input type="hidden" name="action" value={a} />
                    </SubmitForm>
                  ))}
                </div>
                <table className="w-full text-sm">
                  <thead className="text-left text-muted">
                    <tr>
                      <th className="p-1.5">{t("training.course")}</th>
                      <th className="p-1.5 text-right">{t("training.seats")}</th>
                      <th className="p-1.5 text-right">{t("training.trained")}</th>
                      <th className="p-1.5 text-right">{t("training.budget")}</th>
                      <th className="p-1.5 text-right">{t("training.committed")}</th>
                      <th className="p-1.5 text-right">{t("training.actual")}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line tabular-nums">
                    {detail.report.map((r, i) => (
                      <tr key={i}>
                        <td className="p-1.5">{r.course}</td>
                        <td className="p-1.5 text-right">{r.seats}</td>
                        <td className="p-1.5 text-right">{r.trained}</td>
                        <td className="p-1.5 text-right">{r.budget}</td>
                        <td className="p-1.5 text-right">{r.committed}</td>
                        <td className="p-1.5 text-right">{r.actual}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {detail.status !== "closed" && (
                  <SubmitForm action={addPlanLine} label={t("training.add")}>
                    <input type="hidden" name="id" value={detail.id} />
                    <Select name="course_id" label={t("training.course")} required placeholder="" options={courses} />
                    <Field
                      name="seats"
                      label={t("training.seats")}
                      className="w-20"
                      inputMode="numeric"
                      defaultValue="1"
                    />
                    <Field name="budget" label={t("training.budget")} className="w-28" inputMode="decimal" />
                    {approved.length > 0 && (
                      <Select
                        picker
                        name="need_ids"
                        label={t("training.attachNeeds")}
                        multiple
                        className="w-72"
                        options={approved.map((n) => ({
                          value: n.id,
                          label: `${n.employee} — ${n.course ?? n.skill ?? ""}`,
                        }))}
                      />
                    )}
                  </SubmitForm>
                )}
              </div>
            )}
          </section>
        )}

        <section aria-labelledby="dev" className="card p-4">
          <h2 id="dev" className="mb-2 text-lg font-semibold">
            {t("training.newDevPlan")}
          </h2>
          <p className="mb-2 text-sm text-muted">{t("training.devPlanHint")}</p>
          <SubmitForm action={createDevPlan} label={t("training.create")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <Select
              picker
              name="employee_id"
              label={t("training.employee")}
              required
              placeholder=""
              options={emps.data.map((e) => ({ value: e.id, label: `${e.full_name} (${e.number})` }))}
            />
            <Field name="title" label={t("training.titleField")} required className="w-64" />
            <Field name="ends_on" label={t("training.end")} type="date" />
          </SubmitForm>
        </section>
      </div>
    </>
  );
}
