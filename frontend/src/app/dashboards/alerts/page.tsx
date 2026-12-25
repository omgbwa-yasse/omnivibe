import type { Metadata } from "next";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { alerts, catalogue, type AlertRow, type IndicatorRow } from "@/lib/dashboards";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDateTime } from "@/lib/labels";

import { DashboardTabs } from "../tabs";
import { AlertForm, AlertRowActions } from "./forms";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("dashboards.tabs.alerts") };
}

const OP = { gt: ">", gte: "≥", lt: "<", lte: "≤" } as const;

/** F08 — threshold alerts, checked every night (RG07: notified once when crossed). */
export default async function AlertsPage() {
  const { t, intl } = await getT();
  let rows: AlertRow[] = [];
  let indicators: IndicatorRow[] = [];
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [rows, indicators] = await Promise.all([
      alerts(entity.id).then((r) => r.data),
      catalogue(entity.id).then((r) => r.data),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("dashboards.title"), href: "/dashboards?list=1" }, { label: t("dashboards.tabs.alerts") }]}
      />
      <DashboardTabs current="alerts" />
      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_22rem]">
        {rows.length === 0 ? (
          <div className="card h-fit">
            <EmptyState title={t("dashboards.alert.empty")} />
          </div>
        ) : (
          <ul className="card h-fit divide-y divide-line">
            {rows.map((a) => (
              <li key={a.id} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <div>
                  <p className="font-medium">
                    {a.indicator_label} {OP[a.operator]} {Number(a.threshold)}
                  </p>
                  <p className="text-sm text-muted">
                    {t(`dashboards.period.${a.period}`)}
                    {a.last_checked_at &&
                      ` · ${t("dashboards.alert.last", { value: a.last_value === null ? "—" : Number(a.last_value), date: formatDateTime(a.last_checked_at, intl) })}`}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {!a.is_active ? (
                    <Badge>{t("dashboards.alert.paused")}</Badge>
                  ) : a.triggered ? (
                    <Badge tone="danger">{t("dashboards.alert.triggered")}</Badge>
                  ) : (
                    <Badge tone="success">{t("dashboards.alert.armed")}</Badge>
                  )}
                  <AlertRowActions id={a.id} active={a.is_active} />
                </div>
              </li>
            ))}
          </ul>
        )}
        <aside className="card h-fit p-4">
          <h2 className="mb-3 font-medium">{t("dashboards.alert.new")}</h2>
          <AlertForm entityId={entityId} catalogue={indicators} />
        </aside>
      </div>
    </>
  );
}
