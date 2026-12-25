import type { Metadata } from "next";
import Link from "next/link";
import type { TFunction } from "i18next";

import { DialogSlot } from "@/components/dialog-slot";
import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import {
  equipmentList,
  plans,
  references,
  sites,
  spareParts,
  taskLists,
  units,
  type EquipmentTypeRef,
  type Ref,
} from "@/lib/maintenance";

import {
  addPlan,
  addReference,
  addSite,
  addSparePart,
  addTaskList,
  generatePreventive,
  toggleReference,
} from "../actions";
import { MaintenanceTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("maintenance.config.title") };
}

const SECTIONS = ["types", "failures", "sites", "parts", "tasks", "plans"] as const;
type Section = (typeof SECTIONS)[number];

/** Configuration of module 35: reference lists, sites, spare parts, task lists, maintenance plans. */
export default async function MaintenanceSettings({ searchParams }: { searchParams: Promise<{ tab?: string }> }) {
  const sp = await searchParams;
  const tab: Section = (SECTIONS as readonly string[]).includes(sp.tab ?? "") ? (sp.tab as Section) : "types";
  const { t, intl } = await getT();
  let entityId = 0;
  let data: Awaited<ReturnType<typeof load>>;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    data = await load(entity.id, tab);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const date = (d: string | null) => (d ? new Date(d).toLocaleDateString(intl) : "—");
  const hidden = <input type="hidden" name="entity_id" value={entityId} />;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("maintenance.title"), href: "/maintenance" }, { label: t("maintenance.config.title") }]}
      />
      <MaintenanceTabs current="settings" />
      <nav aria-label={t("maintenance.config.title")} className="flex flex-wrap gap-1 px-4 pt-4">
        {SECTIONS.map((s) => (
          <Link
            key={s}
            href={`/maintenance/settings?tab=${s}`}
            aria-current={tab === s ? "page" : undefined}
            className={tab === s ? "btn-primary h-8" : "btn-secondary h-8"}
          >
            {t(`maintenance.config.tabs.${s}`)}
          </Link>
        ))}
      </nav>
      <div className="grid gap-4 p-4">
        {tab === "types" && (
          <section className="card" aria-labelledby="h-types">
            <header className="flex items-center gap-3 p-3">
              <h2 id="h-types" className="font-medium">
                {t("maintenance.config.tabs.types")}
              </h2>
              <span className="ml-auto">
                <DialogSlot label={t("maintenance.config.addType")}>
                  <SubmitForm action={addReference} label={t("maintenance.config.add")}>
                    {hidden}
                    <input type="hidden" name="kind" value="equipment-types" />
                    <Field name="code" label={t("maintenance.config.code")} required />
                    <Field name="label" label={t("maintenance.config.label")} required />
                    <Field name="prefix" label={t("maintenance.config.prefix")} required maxLength={10} />
                    <Select
                      name="default_criticality"
                      label={t("maintenance.equipment.criticality")}
                      options={["A", "B", "C"].map((c) => ({ value: c, label: c }))}
                      defaultValue="C"
                    />
                    <Field name="meter_unit" label={t("maintenance.config.meterUnit")} placeholder="h, km…" />
                  </SubmitForm>
                </DialogSlot>
              </span>
            </header>
            <RefTable t={t} kind="equipment-types" rows={data.types} extra={(r) => r.prefix} />
          </section>
        )}
        {tab === "failures" &&
          (["failure-modes", "failure-causes", "remedies"] as const).map((kind) => (
            <section key={kind} className="card" aria-labelledby={`h-${kind}`}>
              <header className="flex items-center gap-3 p-3">
                <h2 id={`h-${kind}`} className="font-medium">
                  {t(`maintenance.config.lists.${kind}`)}
                </h2>
                <span className="ml-auto">
                  <DialogSlot label={t("maintenance.config.add")} tone="secondary">
                    <SubmitForm action={addReference} label={t("maintenance.config.add")}>
                      {hidden}
                      <input type="hidden" name="kind" value={kind} />
                      <Field name="code" id={`code-${kind}`} label={t("maintenance.config.code")} required />
                      <Field name="label" id={`label-${kind}`} label={t("maintenance.config.label")} required />
                    </SubmitForm>
                  </DialogSlot>
                </span>
              </header>
              <RefTable t={t} kind={kind} rows={data.refs?.[kind] ?? []} />
            </section>
          ))}
        {tab === "sites" && (
          <section className="card" aria-labelledby="h-sites">
            <header className="flex items-center gap-3 p-3">
              <h2 id="h-sites" className="font-medium">
                {t("maintenance.config.tabs.sites")}
              </h2>
              <span className="ml-auto">
                <DialogSlot label={t("maintenance.config.addSite")}>
                  <SubmitForm action={addSite} label={t("maintenance.config.add")}>
                    {hidden}
                    <Field name="code" label={t("maintenance.config.code")} required />
                    <Field name="name" label={t("maintenance.config.label")} required />
                    <Select
                      name="unit_id"
                      label={t("maintenance.config.unit")}
                      options={data.units.map((u) => ({ value: u.id, label: u.name }))}
                      required
                    />
                    <Field name="address" label={t("maintenance.config.address")} />
                  </SubmitForm>
                </DialogSlot>
              </span>
            </header>
            {data.sites.length === 0 ? (
              <EmptyState title={t("maintenance.config.empty")} />
            ) : (
              <table className="w-full text-sm">
                <thead className="text-left text-muted">
                  <tr>
                    <th className="px-3 py-2">{t("maintenance.config.code")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.label")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.unit")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {data.sites.map((s) => (
                    <tr key={s.id}>
                      <td className="px-3 py-2 font-mono">{s.code}</td>
                      <td className="px-3 py-2">{s.name}</td>
                      <td className="px-3 py-2">{s.unit_name}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        )}
        {tab === "parts" && (
          <section className="card" aria-labelledby="h-parts">
            <header className="flex items-center gap-3 p-3">
              <h2 id="h-parts" className="font-medium">
                {t("maintenance.config.tabs.parts")}
              </h2>
              <span className="ml-auto">
                <DialogSlot label={t("maintenance.config.addPart")}>
                  <SubmitForm action={addSparePart} label={t("maintenance.config.add")}>
                    {hidden}
                    <Field name="code" label={t("maintenance.config.code")} required />
                    <Field name="name" label={t("maintenance.config.label")} required />
                    <Field name="unit" label={t("maintenance.config.partUnit")} defaultValue="pc" />
                    <Field name="unit_cost" type="number" min="0" step="any" label={t("maintenance.config.unitCost")} />
                  </SubmitForm>
                </DialogSlot>
              </span>
            </header>
            {data.parts.length === 0 ? (
              <EmptyState title={t("maintenance.config.empty")} />
            ) : (
              <table className="w-full text-sm">
                <thead className="text-left text-muted">
                  <tr>
                    <th className="px-3 py-2">{t("maintenance.config.code")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.label")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.partUnit")}</th>
                    <th className="px-3 py-2 text-right">{t("maintenance.config.unitCost")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {data.parts.map((p) => (
                    <tr key={p.id}>
                      <td className="px-3 py-2 font-mono">{p.code}</td>
                      <td className="px-3 py-2">{p.name}</td>
                      <td className="px-3 py-2">{p.unit}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{Number(p.unit_cost).toLocaleString(intl)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        )}
        {tab === "tasks" && (
          <section className="card" aria-labelledby="h-tasks">
            <header className="flex items-center gap-3 p-3">
              <h2 id="h-tasks" className="font-medium">
                {t("maintenance.config.tabs.tasks")}
              </h2>
              <span className="ml-auto">
                <DialogSlot label={t("maintenance.config.addTaskList")}>
                  <SubmitForm action={addTaskList} label={t("maintenance.config.add")}>
                    {hidden}
                    <Field name="name" label={t("maintenance.config.label")} required />
                    <Field name="estimated_minutes" type="number" min="0" label={t("maintenance.config.minutes")} />
                    <TextArea
                      name="steps"
                      rows={6}
                      label={t("maintenance.config.steps")}
                      hint={t("maintenance.config.stepsHint")}
                      required
                    />
                  </SubmitForm>
                </DialogSlot>
              </span>
            </header>
            {data.tasks.length === 0 ? (
              <EmptyState title={t("maintenance.config.empty")} />
            ) : (
              <ul className="divide-y divide-line text-sm">
                {data.tasks.map((tl) => (
                  <li key={tl.id} className="p-3">
                    <details>
                      <summary className="cursor-pointer">
                        <span className="font-medium">{tl.name}</span>{" "}
                        <span className="text-muted">
                          {t("maintenance.config.stepCount", { count: tl.steps.length })}
                          {tl.estimated_minutes ? ` · ${tl.estimated_minutes} min` : ""}
                        </span>
                      </summary>
                      <ol className="mt-2 list-decimal ps-6 text-muted">
                        {tl.steps.map((s) => (
                          <li key={s.order}>
                            {s.label}
                            {s.expects_measure && ` (${t("maintenance.config.measure")})`}
                          </li>
                        ))}
                      </ol>
                    </details>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}
        {tab === "plans" && (
          <section className="card" aria-labelledby="h-plans">
            <header className="flex flex-wrap items-center gap-3 p-3">
              <h2 id="h-plans" className="font-medium">
                {t("maintenance.config.tabs.plans")}
              </h2>
              <span className="ml-auto flex gap-2">
                <SubmitForm
                  action={generatePreventive}
                  tone="secondary"
                  label={t("maintenance.config.generate")}
                  confirm={false}
                >
                  {hidden}
                </SubmitForm>
                <DialogSlot label={t("maintenance.config.addPlan")}>
                  <SubmitForm action={addPlan} label={t("maintenance.config.add")}>
                    {hidden}
                    <input type="hidden" name="trigger" value="calendar" />
                    <Field name="name" label={t("maintenance.config.label")} required />
                    <Select
                      picker
                      name="equipment_id"
                      label={t("maintenance.equipment.name")}
                      options={data.equipment.map((e) => ({ value: e.id, label: `${e.code} ${e.name}` }))}
                      required
                    />
                    <Select
                      name="kind"
                      label={t("maintenance.config.planKind")}
                      options={(["preventive", "regulatory"] as const).map((k) => ({
                        value: k,
                        label: t(`maintenance.config.kinds.${k}`),
                      }))}
                    />
                    <Field
                      name="interval_days"
                      type="number"
                      min="1"
                      label={t("maintenance.config.intervalDays")}
                      required
                    />
                    <Field name="last_done_on" type="date" label={t("maintenance.config.lastDone")} />
                    <Select
                      name="task_list_id"
                      label={t("maintenance.config.tabs.tasks")}
                      placeholder="—"
                      options={data.tasks.map((x) => ({ value: x.id, label: x.name }))}
                    />
                    <Field name="inspection_body" label={t("maintenance.config.inspectionBody")} />
                  </SubmitForm>
                </DialogSlot>
              </span>
            </header>
            {data.plans.length === 0 ? (
              <EmptyState title={t("maintenance.config.empty")} />
            ) : (
              <table className="w-full text-sm">
                <thead className="text-left text-muted">
                  <tr>
                    <th className="px-3 py-2">{t("maintenance.config.label")}</th>
                    <th className="px-3 py-2">{t("maintenance.equipment.name")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.planKind")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.intervalDays")}</th>
                    <th className="px-3 py-2">{t("maintenance.config.nextDue")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {data.plans.map((p) => (
                    <tr key={p.id} className={p.is_active ? "" : "text-muted"}>
                      <td className="px-3 py-2">{p.name}</td>
                      <td className="px-3 py-2">{p.equipment_label}</td>
                      <td className="px-3 py-2">{t(`maintenance.config.kinds.${p.kind}`)}</td>
                      <td className="px-3 py-2 tabular-nums">{p.interval_days ?? "—"}</td>
                      <td className="px-3 py-2">{date(p.next_due_on)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        )}
      </div>
    </>
  );
}

async function load(entity: number, tab: Section) {
  const empty = { data: [] };
  const [refs, siteList, unitList, partList, taskList, planList, eqList] = await Promise.all([
    tab === "types" || tab === "failures" ? references(entity) : null,
    tab === "sites" ? sites(entity) : empty,
    tab === "sites" ? units(entity) : empty,
    tab === "parts" ? spareParts(entity) : empty,
    tab === "tasks" || tab === "plans" ? taskLists(entity) : empty,
    tab === "plans" ? plans(entity) : empty,
    tab === "plans" ? equipmentList({ entity, limit: 500 }) : empty,
  ]);
  return {
    refs,
    types: (refs?.["equipment-types"] ?? []) as EquipmentTypeRef[],
    sites: siteList.data,
    units: unitList.data,
    parts: partList.data,
    tasks: taskList.data,
    plans: planList.data,
    equipment: eqList.data,
  };
}

function RefTable<R extends Ref>({
  t,
  kind,
  rows,
  extra,
}: {
  t: TFunction;
  kind: string;
  rows: R[];
  extra?: (r: R) => string;
}) {
  if (rows.length === 0) return <EmptyState title={t("maintenance.config.empty")} />;
  return (
    <ul className="divide-y divide-line text-sm">
      {rows.map((r) => (
        <li key={r.id} className="flex flex-wrap items-center gap-3 px-3 py-2">
          <span className="w-28 font-mono">{r.code}</span>
          <span className={r.is_active ? "" : "text-muted line-through"}>{r.label}</span>
          {extra && <span className="text-muted">{extra(r)}</span>}
          {!r.is_active && <Badge tone="neutral">{t("maintenance.config.archived")}</Badge>}
          <span className="ml-auto">
            <SubmitForm
              action={toggleReference}
              tone="secondary"
              inline
              label={t(r.is_active ? "maintenance.config.archive" : "maintenance.config.restore")}
              confirm={false}
            >
              <input type="hidden" name="kind" value={kind} />
              <input type="hidden" name="id" value={r.id} />
            </SubmitForm>
          </span>
        </li>
      ))}
    </ul>
  );
}
