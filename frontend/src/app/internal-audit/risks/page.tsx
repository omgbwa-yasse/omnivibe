import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entityMembers } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { RISK_TONE, auditRefs, riskRegister, scoreLevel, type AuditRefs, type RiskItemRow } from "@/lib/internal-audit";
import { formatDate } from "@/lib/labels";

import { AuditForm } from "../forms";
import { AuditTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.tabs.risks") };
}

const SCALE = [1, 2, 3, 4, 5];
const TREATMENTS = ["reduce", "accept", "transfer", "avoid"] as const;
const HEAT = {
  low: "bg-success/15",
  medium: "bg-warning/20",
  high: "bg-warning/45",
  critical: "bg-danger/35",
} as const;

/** Add-on audit_risk_register — risk map (likelihood × impact, inherent and residual) feeding the audit plan. */
export default async function RisksPage() {
  const { t, intl } = await getT();
  let refs: AuditRefs;
  let risks: RiskItemRow[];
  let heat: number[][];
  let entityId = 0;
  let people: { value: number; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [r, reg] = await Promise.all([auditRefs(entity.id), riskRegister(entity.id)]);
    refs = r;
    risks = reg.data;
    heat = reg.heat_map;
    if (refs.rights.manage)
      people = await entityMembers(entity.id)
        .then((m) => m.map((x) => ({ value: x.id, label: x.name })))
        .catch(() => []);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const r = refs.rights;
  const scale = SCALE.map((n) => ({ value: n, label: `${n} — ${t(`internalAudit.risks.scale.${n}`)}` }));
  const areas = refs.areas.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }));
  const fields = (x?: RiskItemRow) => (
    <>
      <input type="hidden" name="entity_id" value={entityId} />
      <div className="grid gap-3 sm:grid-cols-[8rem_1fr]">
        <Field name="code" required label={t("internalAudit.risks.code")} defaultValue={x?.code} />
        <Field name="title" required label={t("internalAudit.form.title")} defaultValue={x?.title} />
      </div>
      <TextArea name="description" label={t("internalAudit.risks.description")} defaultValue={x?.description} />
      <div className="grid gap-3 sm:grid-cols-2">
        <Select
          name="area_id"
          label={t("internalAudit.risks.area")}
          placeholder="—"
          options={areas}
          defaultValue={x?.area_id ?? ""}
        />
        <Select
          picker
          name="owner_id"
          label={t("internalAudit.risks.owner")}
          placeholder="—"
          options={people}
          defaultValue={x?.owner_id ?? ""}
        />
        <Select
          name="likelihood"
          label={t("internalAudit.risks.likelihood")}
          options={scale}
          defaultValue={x?.likelihood ?? 3}
        />
        <Select name="impact" label={t("internalAudit.risks.impact")} options={scale} defaultValue={x?.impact ?? 3} />
      </div>
      <TextArea name="controls" label={t("internalAudit.risks.controls")} defaultValue={x?.controls} />
      <div className="grid gap-3 sm:grid-cols-3">
        <Select
          name="residual_likelihood"
          label={t("internalAudit.risks.residualLikelihood")}
          options={scale}
          defaultValue={x?.residual_likelihood ?? 3}
        />
        <Select
          name="residual_impact"
          label={t("internalAudit.risks.residualImpact")}
          options={scale}
          defaultValue={x?.residual_impact ?? 3}
        />
        <Select
          name="treatment"
          label={t("internalAudit.risks.treatment")}
          options={TREATMENTS.map((v) => ({ value: v, label: t(`internalAudit.risks.treatments.${v}`) }))}
          defaultValue={x?.treatment ?? "reduce"}
        />
      </div>
    </>
  );
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("internalAudit.title"), href: "/internal-audit" },
          { label: t("internalAudit.tabs.risks") },
        ]}
      />
      <AuditTabs current="risks" plan={r.report} manage={r.manage} />
      {r.manage && (
        <div className="flex flex-wrap items-center gap-3 px-4 pt-4">
          <AuditForm path="risks" label={t("internalAudit.risks.new")} primary>
            {fields()}
          </AuditForm>
          <p className="text-sm text-muted">{t("internalAudit.risks.help")}</p>
        </div>
      )}
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_20rem]">
        <section className="card">
          <h2 className="border-b border-line px-4 py-3 font-medium">{t("internalAudit.risks.list")}</h2>
          {risks.length === 0 ? (
            <EmptyState title={t("internalAudit.risks.empty")} />
          ) : (
            <ul className="divide-y divide-line">
              {risks.map((x) => (
                <li key={x.id} className="flex flex-col gap-1 px-4 py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm">{x.code}</span>
                    <span className="font-medium">{x.title}</span>
                    <Badge tone={RISK_TONE[scoreLevel(x.residual_score)]}>
                      {t("internalAudit.risks.residual", { n: x.residual_score })}
                    </Badge>
                    <span className="text-xs text-muted">{t("internalAudit.risks.inherent", { n: x.score })}</span>
                    {r.manage && (
                      <span className="ms-auto">
                        <AuditForm path={`risks/${x.id}`} label={t("internalAudit.risks.reassess")}>
                          {fields(x)}
                        </AuditForm>
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-muted">
                    {[x.area_label, x.owner, t(`internalAudit.risks.treatments.${x.treatment}`)]
                      .filter(Boolean)
                      .join(" · ")}
                    {x.assessed_on &&
                      ` · ${t("internalAudit.risks.assessed", { date: formatDate(x.assessed_on, intl) })}`}
                  </p>
                  {x.controls && <p className="text-sm whitespace-pre-line">{x.controls}</p>}
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="card h-fit p-4">
          <h2 className="mb-3 font-medium">{t("internalAudit.risks.heatMap")}</h2>
          <div className="grid grid-cols-[1.5rem_repeat(5,1fr)] gap-1 text-center text-xs">
            {heat.map((row, i) => (
              <div key={i} className="contents">
                <span className="self-center text-muted">{5 - i}</span>
                {row.map((n, j) => (
                  <span
                    key={j}
                    title={`${t("internalAudit.risks.impact")} ${5 - i} × ${t("internalAudit.risks.likelihood")} ${j + 1}`}
                    className={`rounded py-2 font-medium ${HEAT[scoreLevel((5 - i) * (j + 1))]}`}
                  >
                    {n || ""}
                  </span>
                ))}
              </div>
            ))}
            <span />
            {SCALE.map((n) => (
              <span key={n} className="text-muted">
                {n}
              </span>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted">{t("internalAudit.risks.axes")}</p>
        </section>
      </div>
    </>
  );
}
