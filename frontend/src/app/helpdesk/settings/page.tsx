import type { Metadata } from "next";

import { DialogSlot } from "@/components/dialog-slot";
import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { helpdeskRefs, type HelpdeskRefs } from "@/lib/helpdesk";
import { request } from "@/lib/api";

import { addConfigValue, deleteSla, saveSla, setCategoryTeam, toggleConfigValue } from "../actions";
import { HelpdeskTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("helpdesk.config.title") };
}

const PRIORITIES = ["low", "medium", "high", "critical"] as const;

/** SD01 — categories and their default team, SLA per category × priority, asset types. Admin only (Django). */
export default async function HelpdeskSettings() {
  const { t } = await getT();
  let entityId = 0;
  let refs: HelpdeskRefs;
  let units: { id: number; name: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [refs, units] = await Promise.all([
      helpdeskRefs(entity.id),
      request<{ data: { id: number; name: string }[] }>("GET", `/units?entity=${entity.id}`).then((r) => r.data),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const hidden = <input type="hidden" name="entity_id" value={entityId} />;
  const teamOptions = units.map((u) => ({ value: u.id, label: u.name }));
  const catLabel = (id: number | null) =>
    id === null ? t("helpdesk.config.allCategories") : (refs.categories.find((c) => c.id === id)?.label ?? "?");
  const toggle = (kind: string, id: number, active: boolean) => (
    <SubmitForm
      action={toggleConfigValue}
      tone="secondary"
      inline
      confirm={false}
      label={t(active ? "helpdesk.config.archive" : "helpdesk.config.restore")}
    >
      <input type="hidden" name="kind" value={kind} />
      <input type="hidden" name="id" value={id} />
    </SubmitForm>
  );
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("helpdesk.title"), href: "/helpdesk" }, { label: t("helpdesk.config.title") }]}
      />
      <HelpdeskTabs current="settings" />
      <div className="grid gap-4 p-4 xl:grid-cols-2">
        <section className="card" aria-labelledby="h-cat">
          <header className="flex items-center gap-3 p-3">
            <h2 id="h-cat" className="font-medium">
              {t("helpdesk.config.categories")}
            </h2>
            <span className="ml-auto">
              <DialogSlot label={t("helpdesk.config.addCategory")}>
                <SubmitForm action={addConfigValue} label={t("helpdesk.config.add")}>
                  {hidden}
                  <input type="hidden" name="kind" value="categories" />
                  <Field name="code" label={t("helpdesk.config.code")} required />
                  <Field name="label" label={t("helpdesk.config.label")} required />
                  <Select name="team_id" label={t("helpdesk.config.team")} options={teamOptions} placeholder="—" />
                </SubmitForm>
              </DialogSlot>
            </span>
          </header>
          {refs.categories.length === 0 ? (
            <EmptyState title={t("helpdesk.config.empty")} />
          ) : (
            <ul className="divide-y divide-line text-sm">
              {refs.categories.map((c) => (
                <li key={c.id} className="flex flex-wrap items-center gap-3 px-3 py-2">
                  <span className={c.is_active ? "font-medium" : "text-muted line-through"}>{c.label}</span>
                  {!c.is_active && <Badge tone="neutral">{t("helpdesk.config.archived")}</Badge>}
                  <span className="ml-auto flex items-center gap-2">
                    <SubmitForm
                      action={setCategoryTeam}
                      tone="secondary"
                      inline
                      confirm={false}
                      label={t("helpdesk.config.setTeam")}
                    >
                      <input type="hidden" name="id" value={c.id} />
                      <Select
                        name="team_id"
                        id={`team-${c.id}`}
                        label={t("helpdesk.config.team")}
                        className="w-48"
                        options={teamOptions}
                        placeholder={t("helpdesk.config.noTeam")}
                        defaultValue={c.team_id ?? ""}
                      />
                    </SubmitForm>
                    {toggle("categories", c.id, c.is_active)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card" aria-labelledby="h-sla">
          <header className="flex items-center gap-3 p-3">
            <h2 id="h-sla" className="font-medium">
              {t("helpdesk.config.sla")}
            </h2>
            <span className="ml-auto">
              <DialogSlot label={t("helpdesk.config.addRule")}>
                <SubmitForm action={saveSla} label={t("helpdesk.config.add")}>
                  {hidden}
                  <p className="text-sm text-muted">{t("helpdesk.config.slaHint")}</p>
                  <Select
                    name="category_id"
                    label={t("helpdesk.config.categories")}
                    placeholder={t("helpdesk.config.allCategories")}
                    options={refs.categories.filter((c) => c.is_active).map((c) => ({ value: c.id, label: c.label }))}
                  />
                  <Select
                    name="priority"
                    label={t("helpdesk.form.priority")}
                    options={PRIORITIES.map((p) => ({ value: p, label: t(`helpdesk.priority.${p}`) }))}
                    required
                  />
                  <Field name="response_hours" type="number" min="1" label={t("helpdesk.config.response")} required />
                  <Field
                    name="resolution_hours"
                    type="number"
                    min="1"
                    label={t("helpdesk.config.resolution")}
                    required
                  />
                </SubmitForm>
              </DialogSlot>
            </span>
          </header>
          {refs.sla_rules.length === 0 ? (
            <EmptyState title={t("helpdesk.config.empty")} />
          ) : (
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="px-3 py-2">{t("helpdesk.config.categories")}</th>
                  <th className="px-3 py-2">{t("helpdesk.form.priority")}</th>
                  <th className="px-3 py-2 text-right">{t("helpdesk.config.response")}</th>
                  <th className="px-3 py-2 text-right">{t("helpdesk.config.resolution")}</th>
                  <th className="px-3 py-2" />
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {[...refs.sla_rules]
                  .sort(
                    (a, b) =>
                      catLabel(a.category_id).localeCompare(catLabel(b.category_id)) ||
                      PRIORITIES.indexOf(a.priority) - PRIORITIES.indexOf(b.priority),
                  )
                  .map((r) => (
                    <tr key={r.id}>
                      <td className="px-3 py-2">{catLabel(r.category_id)}</td>
                      <td className="px-3 py-2">{t(`helpdesk.priority.${r.priority}`)}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{r.response_hours}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{r.resolution_hours}</td>
                      <td className="px-3 py-2 text-right">
                        <SubmitForm action={deleteSla} tone="secondary" inline label={t("helpdesk.config.delete")}>
                          <input type="hidden" name="id" value={r.id} />
                        </SubmitForm>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="card" aria-labelledby="h-types">
          <header className="flex items-center gap-3 p-3">
            <h2 id="h-types" className="font-medium">
              {t("helpdesk.config.assetTypes")}
            </h2>
            <span className="ml-auto">
              <DialogSlot label={t("helpdesk.config.addType")}>
                <SubmitForm action={addConfigValue} label={t("helpdesk.config.add")}>
                  {hidden}
                  <input type="hidden" name="kind" value="asset-types" />
                  <Field name="code" id="type-code" label={t("helpdesk.config.code")} required />
                  <Field name="label" id="type-label" label={t("helpdesk.config.label")} required />
                  <Field name="prefix" label={t("helpdesk.config.prefix")} required maxLength={10} />
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" name="is_workstation" value="true" />
                    {t("helpdesk.config.workstation")}
                  </label>
                </SubmitForm>
              </DialogSlot>
            </span>
          </header>
          {refs.asset_types.length === 0 ? (
            <EmptyState title={t("helpdesk.config.empty")} />
          ) : (
            <ul className="divide-y divide-line text-sm">
              {refs.asset_types.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-3 px-3 py-2">
                  <span className="w-16 font-mono">{x.prefix}</span>
                  <span className={x.is_active ? "" : "text-muted line-through"}>{x.label}</span>
                  {!x.is_active && <Badge tone="neutral">{t("helpdesk.config.archived")}</Badge>}
                  <span className="ml-auto">{toggle("asset-types", x.id, x.is_active)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
