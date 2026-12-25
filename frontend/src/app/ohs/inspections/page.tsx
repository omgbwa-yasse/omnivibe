import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { formatDate, today } from "@/lib/labels";
import { ACTION_TONE, inspections, me, references } from "@/lib/ohs";

import { inspectionStep, planInspection } from "../actions";
import { Files } from "../files";
import { OhsTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("ohs.tabs.inspections") };
}

const TONE = { planned: "info", done: "success", cancelled: "neutral" } as const;

/** F10 — inspections planned on a checklist, answered point by point; failed points become actions. */
export default async function InspectionsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("errors.noEntity")} />;
  let rows, mine, refs;
  try {
    [rows, mine, refs] = await Promise.all([inspections(entity.id), me(entity.id), references(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const manage = mine.rights.manage;
  const sites = refs.sites.filter((s) => s.is_active);
  return (
    <>
      <ControlPanel crumbs={[{ label: t("ohs.title"), href: "/ohs" }, { label: t("ohs.tabs.inspections") }]} />
      <OhsTabs current="/ohs/inspections" rights={mine.rights} />
      <div className="space-y-4 p-4">
        {rows.length === 0 && <p className="text-sm text-muted">{t("ohs.none")}</p>}
        {rows.map((x) => (
          <section key={x.id} className="card p-4">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-semibold">
                <span className="font-mono">{x.number}</span> — {x.template}
              </h2>
              <Badge tone={TONE[x.status as keyof typeof TONE] ?? "neutral"}>{t(`ohs.inspStatus.${x.status}`)}</Badge>
              {x.late && <Badge tone="danger">{t("ohs.late")}</Badge>}
              {x.score !== null && <Badge tone={x.score >= 80 ? "success" : "warning"}>{x.score} %</Badge>}
              <span className="ml-auto text-sm text-muted">
                {[x.site, x.zone].filter(Boolean).join(" / ")} · {formatDate(x.done_on ?? x.planned_on, intl)}
                {x.inspector && ` · ${x.inspector}`}
              </span>
            </div>
            {x.status === "planned" && manage && (
              <div className="mt-2 flex flex-wrap gap-2">
                <SubmitForm action={inspectionStep} label={t("ohs.recordInspection")} className="space-y-2">
                  <input type="hidden" name="id" value={x.id} />
                  <input type="hidden" name="step" value="record" />
                  {x.items.map((it) => (
                    <fieldset key={it.code} className="flex flex-wrap items-center gap-3 text-sm">
                      <legend className="sr-only">{it.label}</legend>
                      <span className="w-72">{it.label}</span>
                      {["ok", "ko", "na"].map((v) => (
                        <label key={v} className="flex items-center gap-1">
                          <input
                            type="radio"
                            name={`answer_${it.code}`}
                            value={v}
                            required
                            defaultChecked={v === "ok"}
                          />
                          {t(`ohs.answer.${v}`)}
                        </label>
                      ))}
                    </fieldset>
                  ))}
                  <TextArea name="notes" label={t("ohs.note")} className="w-full" rows={2} />
                  <Field name="done_on" label={t("ohs.doneOn")} type="date" defaultValue={today()} max={today()} />
                </SubmitForm>
                <SubmitForm action={inspectionStep} label={t("ohs.cancel")} tone="secondary">
                  <input type="hidden" name="id" value={x.id} />
                  <input type="hidden" name="step" value="cancel" />
                </SubmitForm>
              </div>
            )}
            {x.status === "done" && (
              <div className="mt-2 text-sm">
                {x.failed.length > 0 ? (
                  <ul className="list-disc ps-5">
                    {x.failed.map((f) => (
                      <li key={f.code} className="text-danger-text">
                        {f.label}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-success-text">{t("ohs.allOk")}</p>
                )}
                {x.notes && <p className="mt-1 whitespace-pre-line text-muted">{x.notes}</p>}
                <div className="mt-2">
                  <Files kind="inspections" targetId={x.id} files={x.attachments} canAdd={manage} canRemove={manage} />
                </div>
                {x.actions.map((a) => (
                  <p key={a.id} className="mt-1 flex items-center gap-2">
                    <Badge tone={ACTION_TONE[a.status] ?? "neutral"}>{t(`ohs.actionStatus.${a.status}`)}</Badge>
                    {a.title} · {formatDate(a.due_on, intl)}
                  </p>
                ))}
                {manage && x.failed.length > 0 && (
                  <div className="mt-2">
                    <SubmitForm action={inspectionStep} label={t("ohs.addAction")} tone="secondary">
                      <input type="hidden" name="id" value={x.id} />
                      <input type="hidden" name="step" value="action" />
                      <Field name="title" label={t("ohs.action")} required className="w-72" />
                      <Field name="due_on" label={t("ohs.dueOn")} type="date" min={today()} />
                    </SubmitForm>
                  </div>
                )}
              </div>
            )}
          </section>
        ))}

        {manage && sites.length > 0 && (
          <section aria-labelledby="plan" className="card p-4">
            <h2 id="plan" className="mb-2 text-lg font-semibold">
              {t("ohs.planInspection")}
            </h2>
            <SubmitForm action={planInspection} label={t("ohs.plan")} inline>
              <input type="hidden" name="entity_id" value={entity.id} />
              <Select
                name="site_id"
                label={t("ohs.site")}
                required
                placeholder=""
                options={sites.map((s) => ({ value: s.id, label: s.name }))}
              />
              <Select
                name="template_id"
                label={t("ohs.checklist")}
                required
                placeholder=""
                options={refs.templates.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.name }))}
              />
              <Field name="planned_on" label={t("ohs.plannedOn")} type="date" required defaultValue={today()} />
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
