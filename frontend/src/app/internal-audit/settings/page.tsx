import type { Metadata } from "next";

import { DialogSlot } from "@/components/dialog-slot";
import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, entityMembers, type Member, type UnitRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { RISK_TONE, auditRefs, type AuditRefs } from "@/lib/internal-audit";

import { AuditForm } from "../forms";
import { AuditTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.tabs.settings") };
}

const RISKS = ["low", "medium", "high", "critical"] as const;

/** F01 — audit types (prefix, standard, template programme) and the audit universe (internal_audit.manage). */
export default async function AuditSettingsPage() {
  const { t } = await getT();
  let refs: AuditRefs;
  let entityId = 0;
  let units: UnitRow[] = [];
  let members: Member[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await auditRefs(entity.id);
    if (refs.rights.manage)
      [units, members] = await Promise.all([
        allRows<UnitRow>(Unit.where("entity", "=", entity.id).orderBy("name", "asc")).catch(() => []),
        entityMembers(entity.id).catch(() => []),
      ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const crumbs = [
    { label: t("internalAudit.title"), href: "/internal-audit" },
    { label: t("internalAudit.tabs.settings") },
  ];
  if (!refs.rights.manage) {
    return (
      <>
        <ControlPanel crumbs={crumbs} />
        <AuditTabs current="settings" />
        <div className="p-4">
          <EmptyState title={t("internalAudit.settings.forbidden")} />
        </div>
      </>
    );
  }
  const unitOpts = units.map((u) => ({ value: u.id, label: u.name }));
  const people = members.map((m) => ({ value: m.id, label: m.name }));
  const riskOpts = RISKS.map((r) => ({ value: r, label: t(`internalAudit.risk.${r}`) }));
  const item = "rounded-lg border border-line";
  const common = (p: string, x?: { code: string; labels: Record<string, string>; is_active: boolean }) => (
    <>
      {x ? (
        <input type="hidden" name="code" value={x.code} />
      ) : (
        <Field id={`${p}-code`} name="code" required label={t("internalAudit.settings.code")} />
      )}
      <Field
        id={`${p}-fr`}
        name="labels.fr"
        required
        label={t("internalAudit.settings.labelFr")}
        defaultValue={x?.labels.fr ?? ""}
      />
      <Field
        id={`${p}-en`}
        name="labels.en"
        label={t("internalAudit.settings.labelEn")}
        defaultValue={x?.labels.en ?? ""}
      />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="is_active" defaultChecked={x?.is_active ?? true} />{" "}
        {t("internalAudit.settings.active")}
      </label>
    </>
  );
  return (
    <>
      <ControlPanel crumbs={crumbs} />
      <AuditTabs current="settings" plan manage />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-medium">{t("internalAudit.settings.areas")}</h2>
          <p className="text-sm text-muted">{t("internalAudit.settings.areasHelp")}</p>
          {[...refs.areas, undefined].map((x) => {
            const p = `area-${x?.code ?? "new"}`;
            return (
              <details key={x?.id ?? "new"} className={item}>
                <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2 text-sm">
                  {x ? (
                    <>
                      <span className="font-medium">{x.label}</span>
                      <Badge tone={RISK_TONE[x.risk]}>{t(`internalAudit.risk.${x.risk}`)}</Badge>
                      {!x.is_active && <Badge tone="neutral">{t("internalAudit.settings.archived")}</Badge>}
                    </>
                  ) : (
                    <span className="font-medium">{t("internalAudit.settings.newArea")}</span>
                  )}
                </summary>
                <div className="border-t border-line p-3">
                  <DialogSlot
                    label={t("internalAudit.edit", { defaultValue: "Modifier" })}
                    icon={false}
                    tone="secondary"
                  >
                    <AuditForm path="references/areas" label={t("internalAudit.save")} bools={["is_active"]}>
                      <input type="hidden" name="entity_id" value={entityId} />
                      {common(p, x)}
                      <Select
                        id={`${p}-risk`}
                        name="risk"
                        label={t("internalAudit.settings.risk")}
                        options={riskOpts}
                        defaultValue={x?.risk ?? "medium"}
                      />
                      <Select
                        id={`${p}-unit`}
                        name="unit_id"
                        label={t("internalAudit.unit")}
                        placeholder="—"
                        options={unitOpts}
                        defaultValue={x?.unit_id ?? ""}
                      />
                      <Select
                        picker
                        id={`${p}-owner`}
                        name="owner_id"
                        label={t("internalAudit.settings.owner")}
                        placeholder="—"
                        options={people}
                        defaultValue={x?.owner_id ?? ""}
                      />
                      <Field
                        id={`${p}-cycle`}
                        name="cycle_months"
                        type="number"
                        min="1"
                        max="120"
                        label={t("internalAudit.settings.cycle")}
                        hint={t("internalAudit.settings.cycleHint")}
                        defaultValue={x?.cycle_months ?? ""}
                      />
                      <Field
                        id={`${p}-last`}
                        name="last_audit_on"
                        type="date"
                        label={t("internalAudit.lastAudit")}
                        defaultValue={x?.last_audit_on ?? ""}
                      />
                      <TextArea
                        id={`${p}-desc`}
                        name="description"
                        rows={2}
                        label={t("internalAudit.settings.description")}
                        defaultValue={x?.description ?? ""}
                      />
                    </AuditForm>
                  </DialogSlot>
                </div>
              </details>
            );
          })}
        </section>

        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-medium">{t("internalAudit.settings.types")}</h2>
          {[...refs.types, undefined].map((x) => {
            const p = `type-${x?.code ?? "new"}`;
            return (
              <details key={x?.id ?? "new"} className={item}>
                <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2 text-sm">
                  {x ? (
                    <>
                      <span className="font-medium">{x.label}</span>
                      <span className="text-muted">
                        {x.prefix} · {t("internalAudit.settings.questions", { count: x.checklist.length })}
                      </span>
                      {!x.is_active && <Badge tone="neutral">{t("internalAudit.settings.archived")}</Badge>}
                    </>
                  ) : (
                    <span className="font-medium">{t("internalAudit.settings.newType")}</span>
                  )}
                </summary>
                <div className="border-t border-line p-3">
                  <DialogSlot
                    label={t("internalAudit.edit", { defaultValue: "Modifier" })}
                    icon={false}
                    tone="secondary"
                  >
                    <AuditForm path="references/types" label={t("internalAudit.save")} bools={["is_active"]}>
                      <input type="hidden" name="entity_id" value={entityId} />
                      {common(p, x)}
                      <Field
                        id={`${p}-prefix`}
                        name="prefix"
                        required
                        label={t("internalAudit.settings.prefix")}
                        defaultValue={x?.prefix ?? ""}
                      />
                      <Field
                        id={`${p}-std`}
                        name="standard"
                        label={t("internalAudit.settings.standard")}
                        defaultValue={x?.standard ?? ""}
                      />
                      <TextArea
                        id={`${p}-checklist`}
                        name="checklist"
                        rows={5}
                        label={t("internalAudit.settings.checklist")}
                        hint={t("internalAudit.settings.checklistHint")}
                        defaultValue={x?.checklist.join("\n") ?? ""}
                      />
                    </AuditForm>
                  </DialogSlot>
                </div>
              </details>
            );
          })}
        </section>
      </div>
    </>
  );
}
