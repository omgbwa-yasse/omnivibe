import type { Metadata } from "next";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { type Step, scenariosOf } from "@/lib/collections";
import { currentEntity } from "@/lib/entity";

import { deleteStep, saveStep } from "../actions";
import { CollectionTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("collections.tabs.scenarios") };
}

/** Module 126 — reminder scenarios: levels, delays, channel and text (placeholders listed in the form). */
export default async function ScenariosPage() {
  const { t } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list;
  try {
    list = await scenariosOf(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const admin = list.can.includes("collections.admin");
  const stepForm = (scenarioId: string, s?: Step, next = 1) => (
    <>
      <input type="hidden" name="scenario_id" value={scenarioId} />
      {s && <input type="hidden" name="id" value={s.id} />}
      <Field
        name="level"
        type="number"
        min={1}
        max={20}
        label={t("collections.level")}
        required
        defaultValue={s?.level ?? next}
      />
      <Field
        name="days_after_due"
        type="number"
        min={0}
        label={t("collections.daysAfterDue")}
        required
        defaultValue={s?.days_after_due}
      />
      <Select
        name="channel"
        label={t("collections.channelLabel")}
        defaultValue={s?.channel ?? "email"}
        options={(["email", "sms", "letter", "call"] as const).map((c) => ({
          value: c,
          label: t(`collections.channel.${c}`),
        }))}
      />
      <Field name="subject" label={t("collections.subject")} required defaultValue={s?.subject} />
      <label className="flex flex-col gap-1 text-sm">
        <span>{t("collections.text")}</span>
        <textarea name="body" required rows={6} defaultValue={s?.body} className="input min-h-32" />
        <span className="text-xs text-muted">{t("collections.placeholders")}</span>
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="escalate" defaultChecked={s?.escalate} className="size-4" />
        {t("collections.escalateStep")}
      </label>
    </>
  );

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("collections.title"), href: "/collections" }, { label: t("collections.tabs.scenarios") }]}
      />
      <CollectionTabs current="scenarios" />
      <div className="flex flex-col gap-4 p-4">
        {list.data.map((sc) => (
          <section key={sc.id} className="card" aria-labelledby={`h-${sc.id}`}>
            <div className="flex flex-wrap items-center gap-3 p-3">
              <h2 id={`h-${sc.id}`} className="font-medium">
                {sc.name}
              </h2>
              {sc.is_default && <Badge tone="brand">{t("collections.defaultScenario")}</Badge>}
              {admin && (
                <span className="ml-auto">
                  <SubmitForm action={saveStep} tone="secondary" label={t("collections.addStep")}>
                    {stepForm(sc.id, undefined, (sc.steps.at(-1)?.level ?? 0) + 1)}
                  </SubmitForm>
                </span>
              )}
            </div>
            <ol className="divide-y divide-line text-sm">
              {sc.steps.map((s) => (
                <li key={s.id} className="flex flex-wrap items-center gap-3 p-3">
                  <span className="font-medium">{t("collections.levelN", { level: s.level })}</span>
                  <span>{t("collections.afterDays", { count: s.days_after_due })}</span>
                  <span>{t(`collections.channel.${s.channel}`)}</span>
                  <span className="text-muted">{s.subject}</span>
                  {s.escalate && <Badge tone="danger">{t("collections.escalateBadge")}</Badge>}
                  {admin && (
                    <span className="ml-auto flex gap-1">
                      <SubmitForm action={saveStep} tone="secondary" label={t("collections.edit")}>
                        {stepForm(sc.id, s)}
                      </SubmitForm>
                      <SubmitForm action={deleteStep} tone="secondary" label={t("collections.delete")}>
                        <input type="hidden" name="id" value={s.id} />
                      </SubmitForm>
                    </span>
                  )}
                </li>
              ))}
            </ol>
          </section>
        ))}
      </div>
    </>
  );
}
