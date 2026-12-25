import type { Metadata } from "next";

import { DialogSlot } from "@/components/dialog-slot";
import { Field, Select } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { legalRefs, type DeadlineRule, type LegalRefs } from "@/lib/legal";

import { ReferenceForm } from "../forms";
import { LegalTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("legal.tabs.settings") };
}

const KINDS = ["litigation", "pre_litigation", "advice", "regulatory"] as const;
const DEADLINE_KINDS = ["appeal", "opposition", "cassation", "submission", "payment", "other"] as const;
const UNITS = ["days", "working_days", "months"] as const;

/** F01 / F06 — reference data of the legal department: matter types, jurisdictions, deadline rules (legal.manage). */
export default async function LegalSettingsPage() {
  const { t } = await getT();
  let refs: LegalRefs;
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await legalRefs(entity.id);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const crumbs = [{ label: t("legal.title"), href: "/legal" }, { label: t("legal.tabs.settings") }];
  if (!refs.rights.manage) {
    return (
      <>
        <ControlPanel crumbs={crumbs} />
        <LegalTabs current="settings" />
        <div className="p-4">
          <EmptyState title={t("legal.settings.forbidden")} />
        </div>
      </>
    );
  }
  const kindOpts = KINDS.map((k) => ({ value: k, label: t(`legal.kind.${k}`) }));
  const dlKindOpts = DEADLINE_KINDS.map((k) => ({ value: k, label: t(`legal.deadlineKind.${k}`) }));
  const unitOpts = UNITS.map((u) => ({ value: u, label: t(`legal.settings.unit.${u}`) }));
  const ruleFields = (r?: DeadlineRule) => {
    const p = `rule-${r?.code ?? "new"}`;
    return (
      <>
        <Field
          id={`${p}-duration`}
          name="duration"
          type="number"
          min="1"
          required
          label={t("legal.settings.duration")}
          defaultValue={r?.duration ?? ""}
        />
        <Select
          id={`${p}-unit`}
          name="unit"
          label={t("legal.settings.unitLabel")}
          options={unitOpts}
          defaultValue={r?.unit ?? "days"}
        />
        <Select
          id={`${p}-kind`}
          name="kind"
          label={t("legal.form.deadlineKind")}
          options={dlKindOpts}
          defaultValue={r?.kind ?? "other"}
        />
        <Field id={`${p}-trigger`} name="trigger" label={t("legal.settings.trigger")} defaultValue={r?.trigger ?? ""} />
        <Field
          id={`${p}-basis`}
          name="legal_basis"
          label={t("legal.settings.legalBasis")}
          defaultValue={r?.legal_basis ?? ""}
        />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="extend_to_working_day" defaultChecked={r?.extend_to_working_day ?? true} />{" "}
          {t("legal.settings.extend")}
        </label>
      </>
    );
  };
  const section = "card flex flex-col gap-3 p-4";
  const item = "rounded-lg border border-line";
  return (
    <>
      <ControlPanel crumbs={crumbs} />
      <LegalTabs current="settings" manage />
      <div className="flex flex-col gap-4 p-4">
        <section className={section}>
          <h2 className="font-medium">{t("legal.settings.rules")}</h2>
          <p className="text-sm text-muted">{t("legal.settings.rulesHelp")}</p>
          {refs.rules.map((r) => (
            <details key={r.id} className={item}>
              <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2 text-sm">
                <span className="font-medium">{r.label}</span>
                <span className="text-muted">
                  {r.duration} {t(`legal.settings.unit.${r.unit}`)}
                  {r.trigger && ` · ${r.trigger}`}
                </span>
                {!r.is_active && <Badge tone="neutral">{t("legal.settings.archived")}</Badge>}
              </summary>
              <div className="border-t border-line p-3">
                <DialogSlot label={"Modifier"} icon={false} tone="secondary">
                  <ReferenceForm entityId={entityId} kind="rules" initial={r}>
                    {ruleFields(r)}
                  </ReferenceForm>
                </DialogSlot>
              </div>
            </details>
          ))}
          <details className={item}>
            <summary className="cursor-pointer px-3 py-2 text-sm font-medium">{t("legal.settings.newRule")}</summary>
            <div className="border-t border-line p-3">
              <ReferenceForm entityId={entityId} kind="rules">
                {ruleFields()}
              </ReferenceForm>
            </div>
          </details>
        </section>

        <section className={section}>
          <h2 className="font-medium">{t("legal.settings.types")}</h2>
          {[...refs.types, undefined].map((x) => {
            const p = `type-${x?.code ?? "new"}`;
            return (
              <details key={x?.id ?? "new"} className={item}>
                <summary className="flex cursor-pointer flex-wrap items-center gap-2 px-3 py-2 text-sm">
                  {x ? (
                    <>
                      <span className="font-medium">{x.label}</span>
                      <span className="text-muted">
                        {x.prefix} · {t(`legal.kind.${x.kind}`)}
                      </span>
                      {!x.is_active && <Badge tone="neutral">{t("legal.settings.archived")}</Badge>}
                    </>
                  ) : (
                    <span className="font-medium">{t("legal.settings.newType")}</span>
                  )}
                </summary>
                <div className="border-t border-line p-3">
                  <DialogSlot label={"Modifier"} icon={false} tone="secondary">
                    <ReferenceForm entityId={entityId} kind="types" initial={x}>
                      <Field
                        id={`${p}-prefix`}
                        name="prefix"
                        required
                        label={t("legal.settings.prefix")}
                        defaultValue={x?.prefix ?? ""}
                      />
                      <Select
                        id={`${p}-kind`}
                        name="kind"
                        label={t("legal.settings.kind")}
                        options={kindOpts}
                        defaultValue={x?.kind ?? "litigation"}
                      />
                      <Field
                        id={`${p}-review`}
                        name="review_days"
                        type="number"
                        min="0"
                        label={t("legal.settings.reviewDays")}
                        defaultValue={x?.review_days ?? ""}
                      />
                    </ReferenceForm>
                  </DialogSlot>
                </div>
              </details>
            );
          })}
        </section>

        <section className={section}>
          <h2 className="font-medium">{t("legal.settings.jurisdictions")}</h2>
          {[...refs.jurisdictions, undefined].map((j) => (
            <details key={j?.id ?? "new"} className={item}>
              <summary className="flex cursor-pointer items-center gap-2 px-3 py-2 text-sm">
                <span className="font-medium">{j ? j.label : t("legal.settings.newJurisdiction")}</span>
                {j && !j.is_active && <Badge tone="neutral">{t("legal.settings.archived")}</Badge>}
              </summary>
              <div className="border-t border-line p-3">
                <DialogSlot label={"Modifier"} icon={false} tone="secondary">
                  <ReferenceForm entityId={entityId} kind="jurisdictions" initial={j} />
                </DialogSlot>
              </div>
            </details>
          ))}
        </section>
      </div>
    </>
  );
}
