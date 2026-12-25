import type { Metadata } from "next";
import Link from "next/link";
import { CalendarClock, CircleCheck, CircleX, HardDrive } from "lucide-react";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  archivesChecklist,
  archivesPermissions,
  filingPlan,
  request,
  retentionSchedule,
  type Checklist,
  type FilingNodeRow,
  type Me,
  type RetentionRuleRow,
} from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { NodeDialog } from "./node-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("archives.plan.title") };
}

/** A01 filing plan (read only; edits open in a dialog); the retention schedule has its own page. */
export default async function PlanPage() {
  const { t } = await getT();
  let entityId = 0;
  let plan: FilingNodeRow[] = [];
  let rules: RetentionRuleRow[] = [];
  let check: Checklist;
  let canManage = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    let me: Me;
    let perms: { manage_plan: boolean };
    [plan, check, me, perms, rules] = await Promise.all([
      filingPlan(entity.id),
      archivesChecklist(entity.id),
      request<Me>("GET", "/auth/me"),
      archivesPermissions(entity.id),
      retentionSchedule(entity.id),
    ]);
    // Only to choose which forms to show: Django refuses writes without archives.manage_plan anyway.
    canManage = me.is_superuser || perms.manage_plan;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const byId = new Map(plan.map((n) => [n.id, n]));
  const depth = (n: FilingNodeRow): number => {
    let d = 0;
    for (let p = n.parent_id; p && d < 10; p = byId.get(p)?.parent_id ?? null) d++;
    return d;
  };
  const items = [
    "filing_plan",
    "retention_rules",
    "storage_space",
    ...(check.antivirus === null ? [] : (["antivirus"] as const)),
  ] as const;
  const providerLabel =
    check.storage_provider === "local"
      ? t("archives.storage.local")
      : t(`archives.storage.providerLabel.${check.storage_provider}`, { defaultValue: check.storage_provider });

  const missing = items.filter((k) => !check[k]);

  return (
    <>
      <ControlPanel crumbs={[{ label: t("archives.title"), href: "/archives" }, { label: t("archives.plan.title") }]} />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          {canManage && <NodeDialog entityId={entityId} plan={plan} rules={rules} />}
          <Link href="/archives/calendar" className="btn-secondary">
            <CalendarClock className="size-4" aria-hidden /> {t("archives.schedule.title")}
          </Link>
          <Link href="/archives/storage" className="btn-secondary">
            <HardDrive className="size-4" aria-hidden /> {t("archives.storage.title")}
          </Link>
          <span
            className={`ms-auto inline-flex items-center gap-1 text-sm ${check.complete ? "text-success-text dark:text-green-300" : "text-warning-text dark:text-amber-300"}`}
            title={providerLabel}
          >
            {check.complete ? (
              <CircleCheck className="size-4" aria-hidden />
            ) : (
              <CircleX className="size-4" aria-hidden />
            )}
            {t(check.complete ? "archives.checklist.complete" : "archives.checklist.incomplete")}
          </span>
        </div>
        {missing.length > 0 && (
          <p className="rounded-md bg-warning-subtle p-2 text-sm text-warning-text dark:bg-amber-900/30 dark:text-amber-200">
            {missing.map((k) => t(`archives.checklist.${k}`)).join(" · ")}
            {check.storage_error && ` — ${check.storage_error}`}
          </p>
        )}
        <section className="card overflow-x-auto" aria-labelledby="plan">
          <h1 id="plan" className="px-4 pt-4 text-xl font-medium">
            {t("archives.plan.title")}
          </h1>
          {!canManage && <p className="px-4 text-sm text-muted">{t("archives.plan.readOnly")}</p>}
          <table className="mt-3 w-full text-sm">
            <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
              <tr>
                {(["code", "heading", "rule", "retention", "finalAction", "documents"] as const).map((c) => (
                  <th key={c} scope="col" className="px-3 py-2 text-start font-medium">
                    {t(`archives.plan.${c}`)}
                  </th>
                ))}
                {canManage && (
                  <th scope="col" className="px-3 py-2">
                    <span className="sr-only">{t("archives.plan.edit")}</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {plan.map((n) => (
                <tr key={n.id} className={`border-t border-line ${n.is_active ? "" : "opacity-60"}`}>
                  <td className="px-3 py-2 font-mono" style={{ paddingInlineStart: `${0.75 + depth(n) * 1.25}rem` }}>
                    {n.code}
                  </td>
                  <td className="px-3 py-2">{n.title}</td>
                  <td className="px-3 py-2">
                    {n.rule ? (
                      <span title={n.rule.legal_reference || undefined}>
                        <span className="font-mono">{n.rule.code}</span>
                        {n.inherited_rule && <span className="text-muted"> · {t("archives.plan.inherited")}</span>}
                      </span>
                    ) : (
                      <span className="text-muted">—</span>
                    )}
                  </td>
                  <td className="px-3 py-2 tabular-nums">
                    {n.rule ? t("archives.plan.years", { count: n.rule.retention_years }) : "—"}
                  </td>
                  <td className="px-3 py-2">{n.rule ? t(`archives.finalAction.${n.rule.final_action}`) : "—"}</td>
                  <td className="px-3 py-2 tabular-nums">{n.documents_count}</td>
                  {canManage && (
                    <td className="px-3 py-1 text-end">
                      <NodeDialog entityId={entityId} plan={plan} rules={rules} node={n} />
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
    </>
  );
}
