import type { Metadata } from "next";
import Link from "next/link";
import { FolderTree } from "lucide-react";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { archivesPermissions, request, retentionSchedule, type Me, type RetentionRuleRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { RuleDialog } from "./rule-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("archives.schedule.title") };
}

/** Retention schedule, apart from the filing plan: each rule is shared by any number of headings. */
export default async function SchedulePage() {
  const { t } = await getT();
  let entityId = 0;
  let rules: RetentionRuleRow[] = [];
  let canManage = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    let me: Me;
    let perms: { manage_plan: boolean };
    [rules, me, perms] = await Promise.all([
      retentionSchedule(entity.id),
      request<Me>("GET", "/auth/me"),
      archivesPermissions(entity.id),
    ]);
    canManage = me.is_superuser || perms.manage_plan;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("archives.title"), href: "/archives" }, { label: t("archives.schedule.title") }]}
      />
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          {canManage && <RuleDialog entityId={entityId} />}
          <Link href="/archives/plan" className="btn-secondary">
            <FolderTree className="size-4" aria-hidden /> {t("archives.plan.title")}
          </Link>
        </div>
        <section className="card overflow-x-auto" aria-labelledby="schedule">
          <h1 id="schedule" className="px-4 pt-4 text-xl font-medium">
            {t("archives.schedule.title")}
          </h1>
          <p className="px-4 text-sm text-muted">{t("archives.schedule.intro")}</p>
          {rules.length === 0 ? (
            <p className="p-4 text-sm text-muted">{t("archives.schedule.empty")}</p>
          ) : (
            <table className="mt-3 w-full text-sm">
              <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
                <tr>
                  {(
                    [
                      ["code", "archives.schedule.code"],
                      ["title", "archives.schedule.ruleTitle"],
                      ["years", "archives.plan.retention"],
                      ["final", "archives.plan.finalAction"],
                      ["legal", "archives.schedule.legalReference"],
                      ["nodes", "archives.schedule.headings"],
                    ] as const
                  ).map(([k, label]) => (
                    <th key={k} scope="col" className="px-3 py-2 text-start font-medium">
                      {t(label)}
                    </th>
                  ))}
                  {canManage && (
                    <th scope="col" className="px-3 py-2">
                      <span className="sr-only">{t("archives.schedule.edit")}</span>
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {rules.map((r) => (
                  <tr key={r.id} className={`border-t border-line align-top ${r.is_active ? "" : "opacity-60"}`}>
                    <td className="px-3 py-2 font-mono">{r.code}</td>
                    <td className="px-3 py-2">{r.title}</td>
                    <td className="px-3 py-2 tabular-nums">{t("archives.plan.years", { count: r.retention_years })}</td>
                    <td className="px-3 py-2">{t(`archives.finalAction.${r.final_action}`)}</td>
                    <td className="max-w-md px-3 py-2">
                      {r.legal_reference || <span className="text-muted">—</span>}
                      {r.legal_text && <p className="mt-1 line-clamp-2 text-xs text-muted">{r.legal_text}</p>}
                    </td>
                    <td className="px-3 py-2 tabular-nums">{r.nodes_count}</td>
                    {canManage && (
                      <td className="px-3 py-1 text-end">
                        <RuleDialog entityId={entityId} rule={r} />
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
