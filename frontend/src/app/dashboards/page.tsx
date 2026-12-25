import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { boards, home, type DashboardRow } from "@/lib/dashboards";
import { NoEntity, currentEntity } from "@/lib/entity";

import { CreateDashboard } from "./create-form";
import { DashboardTabs } from "./tabs";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("dashboards.title") };
}

/** F06 — opens the reader's default dashboard; `?list=1` (or no dashboard yet) shows the list. */
export default async function DashboardsPage({
  searchParams,
}: {
  searchParams: Promise<{ list?: string; archived?: string }>;
}) {
  const sp = await searchParams;
  const { t } = await getT();
  let rows: DashboardRow[] = [];
  let entityId = 0;
  let target: string | null = null;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    if (!sp.list && !sp.archived) target = (await home(entity.id)).id;
    if (!target) rows = (await boards(entity.id, sp.archived === "1")).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  if (target) redirect(`/dashboards/${target}`);
  return (
    <>
      <ControlPanel crumbs={[{ label: t("dashboards.title") }]} />
      <DashboardTabs current="boards" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("dashboards.new")}>
          <CreateDashboard entityId={entityId} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        <div className="flex flex-col gap-2">
          <p className="text-sm">
            <Link
              href={sp.archived ? "/dashboards?list=1" : "/dashboards?archived=1"}
              className="text-brand hover:underline"
            >
              {t(sp.archived ? "dashboards.showActive" : "dashboards.showArchived")}
            </Link>
          </p>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title={t("dashboards.empty")} />
            </div>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((d) => (
                <li key={d.id} className="flex items-center justify-between gap-3 px-4 py-3">
                  <div>
                    <Link href={`/dashboards/${d.id}`} className="font-medium text-brand hover:underline">
                      {d.name}
                    </Link>
                    <p className="text-sm text-muted">
                      {d.owner_name} · {t("dashboards.widgetCount", { count: d.widget_count })}
                      {d.unit_name && ` · ${d.unit_name}`}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    {d.is_entity_default && <Badge tone="brand">{t("dashboards.entityDefault")}</Badge>}
                    <Badge tone={d.visibility === "private" ? "neutral" : "info"}>
                      {t(`dashboards.visibility.${d.visibility}`)}
                    </Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
