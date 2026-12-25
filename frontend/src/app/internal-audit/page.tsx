import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { entityMembers, type Member } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { STATUS_TONE, auditList, auditRefs, type AuditRefs, type AuditRow } from "@/lib/internal-audit";
import { formatDate } from "@/lib/labels";

import { AuditForm } from "./forms";
import { AuditTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("internalAudit.title") };
}

type Search = { scope?: "mine"; state?: "done" | "all"; q?: string };

/** F03 — engagements the user may see, plan and follow-up figures, and the form to plan an audit. */
export default async function InternalAuditPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: AuditRow[] = [];
  let entityId = 0;
  let refs: AuditRefs;
  let members: Member[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    refs = await auditRefs(entity.id);
    [rows, members] = await Promise.all([
      auditList({ entity: entity.id, scope: sp.scope, state: sp.state ?? "open", q: sp.q, limit: 100 }).then(
        (r) => r.data,
      ),
      refs.rights.manage ? entityMembers(entity.id).catch(() => []) : Promise.resolve([] as Member[]),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/internal-audit?${p}`;
  };
  const chip = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;
  const people = members.map((m) => ({ value: m.id, label: m.name }));
  const r = refs.rights;
  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("internalAudit.title") }]}>
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("internalAudit.search")}
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={sp.q}
            placeholder={t("internalAudit.search")}
            className="input"
          />
        </form>
      </ControlPanel>
      <AuditTabs current="audits" plan={r.manage || r.report || r.audit} manage={r.manage} />
      <div className="px-4 pt-4">
        {r.manage && (
          <div className="flex flex-wrap items-center gap-3">
            <AuditForm path="audits" label={t("internalAudit.newAudit")} primary redirectTo>
              <input type="hidden" name="entity_id" value={entityId} />
              <Select
                name="type_id"
                required
                label={t("internalAudit.form.type")}
                options={refs.types.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }))}
              />
              <Field name="title" required label={t("internalAudit.form.title")} />
              <Select
                name="area_id"
                label={t("internalAudit.form.area")}
                placeholder="—"
                options={refs.areas.filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }))}
              />
              <Select
                picker
                name="lead_id"
                required
                label={t("internalAudit.form.lead")}
                placeholder="—"
                options={people}
              />
              <Select picker name="team_ids" multiple label={t("internalAudit.form.team")} options={people} />
              <Select
                picker
                name="auditee_id"
                label={t("internalAudit.form.auditee")}
                hint={t("internalAudit.form.auditeeHint")}
                placeholder="—"
                options={people}
              />
              <Select
                name="plan_id"
                label={t("internalAudit.form.plan")}
                placeholder={t("internalAudit.form.outOfPlan")}
                options={refs.plans.map((p) => ({ value: p.id, label: String(p.year) }))}
              />
              <div className="grid grid-cols-2 gap-3">
                <Field name="planned_start" type="date" label={t("internalAudit.form.start")} />
                <Field name="planned_end" type="date" label={t("internalAudit.form.end")} />
              </div>
              <TextArea name="objectives" rows={2} label={t("internalAudit.form.objectives")} />
            </AuditForm>
          </div>
        )}
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            <nav
              aria-label={t("internalAudit.scope.label")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "mine"] as const).map((s) => (
                <Link key={s ?? "all"} href={href({ scope: s })} className={chip(sp.scope === s)}>
                  {t(`internalAudit.scope.${s ?? "all"}`)}
                </Link>
              ))}
            </nav>
            <nav
              aria-label={t("internalAudit.state")}
              className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
            >
              {([undefined, "done", "all"] as const).map((s) => (
                <Link key={s ?? "open"} href={href({ state: s })} className={chip(sp.state === s)}>
                  {t(`internalAudit.stateFilter.${s ?? "open"}`)}
                </Link>
              ))}
            </nav>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("internalAudit.empty")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((a) => (
                <li key={a.id} className="flex items-start gap-3 px-4 py-3">
                  <div className="min-w-0 flex-1">
                    <Link href={`/internal-audit/${a.id}`} className="font-medium text-brand hover:underline">
                      <span className="font-mono">{a.number}</span> · {a.title}
                    </Link>
                    <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                      <span>{a.type_label}</span>
                      {a.area_label && <span>{a.area_label}</span>}
                      {a.lead_name && <span>{t("internalAudit.leadBy", { name: a.lead_name })}</span>}
                      {a.auditee_name && <span>{t("internalAudit.auditeeIs", { name: a.auditee_name })}</span>}
                      {a.planned_start && <span>{formatDate(a.planned_start, intl)}</span>}
                      {a.plan_year && <span>{t("internalAudit.planYear", { year: a.plan_year })}</span>}
                    </p>
                  </div>
                  <Badge tone={STATUS_TONE[a.status]}>{t(`internalAudit.status.${a.status}`)}</Badge>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
