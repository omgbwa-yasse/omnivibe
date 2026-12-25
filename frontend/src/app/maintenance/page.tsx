import type { Metadata } from "next";
import Link from "next/link";
import { Plus, TriangleAlert, Wrench } from "lucide-react";

import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";
import { STATUS_TONE, workOrders, type WorkOrderRow } from "@/lib/maintenance";

import { MaintenanceTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("maintenance.title") };
}

type Search = { scope?: "mine"; state?: "closed" | "all"; kind?: string; overdue?: "true"; q?: string };

/** Work orders (F08–F12) with the R01 backlog on top (list and dashboard templates). */
export default async function MaintenancePage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  let rows: WorkOrderRow[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const list = await workOrders({
      entity: entity.id,
      state: sp.state ?? "open",
      scope: sp.scope,
      kind: sp.kind,
      overdue: sp.overdue,
      q: sp.q,
      limit: 100,
    });
    rows = list.data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/maintenance?${p}`;
  };
  const chip = (active: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${active ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("maintenance.title") }]}
        actions={
          <>
            <AddonLink addon="maintenance_stock" href="/maintenance/parts-stock" label="Pièces en stock" />
            <Link href="/maintenance/work-orders/new" className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("maintenance.wo.new")}
            </Link>
          </>
        }
      >
        <form role="search" className="w-60">
          <label htmlFor="q" className="sr-only">
            {t("maintenance.search")}
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={sp.q}
            placeholder={t("maintenance.search")}
            className="input"
          />
        </form>
      </ControlPanel>
      <MaintenanceTabs current="work-orders" />

      <div className="flex flex-wrap gap-2 px-4 pt-4">
        <nav
          aria-label={t("maintenance.filters")}
          className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          <Link href={href({ scope: undefined })} className={chip(!sp.scope)}>
            {t("maintenance.scope.all")}
          </Link>
          <Link href={href({ scope: "mine" })} className={chip(sp.scope === "mine")}>
            {t("maintenance.scope.mine")}
          </Link>
        </nav>
        <nav aria-label={t("maintenance.state")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
          <Link href={href({ state: undefined })} className={chip(!sp.state)}>
            {t("maintenance.open")}
          </Link>
          <Link href={href({ state: "closed" })} className={chip(sp.state === "closed")}>
            {t("maintenance.closed")}
          </Link>
          <Link href={href({ overdue: sp.overdue ? undefined : "true" })} className={chip(!!sp.overdue)}>
            {t("maintenance.stats.overdue")}
          </Link>
        </nav>
      </div>

      <div className="p-4">
        {rows.length === 0 ? (
          <div className="card">
            <EmptyState title={t("maintenance.wo.empty")} />
          </div>
        ) : (
          <ul className="card divide-y divide-line">
            {rows.map((wo) => (
              <li key={wo.id} className="flex items-start gap-3 px-4 py-3 hover:bg-gray-100 dark:hover:bg-gray-800">
                <Wrench className="mt-1 size-4 text-muted" aria-hidden />
                <div className="min-w-0 flex-1">
                  <Link href={`/maintenance/work-orders/${wo.id}`} className="font-medium text-brand hover:underline">
                    <span className="font-mono">{wo.number}</span> · {wo.title}
                  </Link>
                  <p className="mt-0.5 flex flex-wrap gap-x-3 text-sm text-muted">
                    <span>{t(`maintenance.kind.${wo.kind}`)}</span>
                    {wo.equipment_label && <span>{wo.equipment_label}</span>}
                    <span>{wo.technician_name ?? t("maintenance.unassigned")}</span>
                    {wo.due_on && (
                      <span className={wo.overdue ? "inline-flex items-center gap-1 font-medium text-danger-text" : ""}>
                        {wo.overdue && <TriangleAlert className="size-3.5" aria-hidden />}
                        {formatDate(wo.due_on, intl)}
                      </span>
                    )}
                  </p>
                </div>
                <div className="flex shrink-0 gap-2">
                  {wo.priority === "urgent" && <Badge tone="danger">{t("maintenance.priority.urgent")}</Badge>}
                  <Badge tone={STATUS_TONE[wo.status]}>{t(`maintenance.status.${wo.status}`)}</Badge>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
