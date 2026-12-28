import type { Metadata } from "next";
import Link from "next/link";

import { DialogSlot } from "@/components/dialog-slot";

import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Unit, allRows, type UnitRow } from "@/lib/api";
import { board, boards, catalogue, type DashboardDetail, type DashboardRow, type IndicatorRow } from "@/lib/dashboards";

import { DashboardTabs } from "../tabs";
import { AddWidgetForm, BoardActions } from "./forms";
import { SortableGrid } from "./sortable-grid";
import { SPAN, WidgetCard } from "./widget";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const d = await board(id).catch(() => null);
  return { title: d?.name ?? (await getT()).t("dashboards.title") };
}

/** F04 — a dashboard: widgets computed by Django for the reader, other dashboards, settings panel. */
export default async function DashboardPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let d: DashboardDetail;
  let others: DashboardRow[] = [];
  let indicators: IndicatorRow[] = [];
  let units: UnitRow[] = [];
  try {
    d = await board(id);
    const editable = d.allowed_actions.includes("edit");
    [others, indicators, units] = await Promise.all([
      boards(d.entity_id).then((r) => r.data),
      editable ? catalogue(d.entity_id).then((r) => r.data) : Promise.resolve([]),
      d.allowed_actions.includes("share")
        ? allRows<UnitRow>(Unit.where("entity", "=", d.entity_id).orderBy("name", "asc")).catch(() => [])
        : Promise.resolve([]),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const editable = d.allowed_actions.includes("edit");
  return (
    <>
      <ControlPanel crumbs={[{ label: t("dashboards.title"), href: "/dashboards?list=1" }, { label: d.name }]}>
        <AddonLink addon="dashboards_share" href={`/dashboards/${d.id}/share`} label="Partager par lien" />
        <AddonLink addon="dashboards_export" href={`/dashboards/${d.id}/export/pptx`} label="PowerPoint" />
        <AddonLink addon="dashboards_export" href={`/dashboards/${d.id}/export/xlsx`} label="Excel" />
        <AddonLink addon="dashboards_studio" href={`/dashboards/${d.id}/studio`} label="Studio" />
      </ControlPanel>
      <DashboardTabs current={null} />
      {others.length > 1 && (
        <nav aria-label={t("dashboards.others")} className="flex flex-wrap gap-1 px-4 pt-3">
          {others.map((o) => (
            <Link
              key={o.id}
              href={`/dashboards/${o.id}`}
              aria-current={o.id === d.id ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${
                o.id === d.id ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"
              }`}
            >
              {o.name}
            </Link>
          ))}
        </nav>
      )}
      <div className="flex flex-col gap-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg font-semibold">{d.name}</h1>
            <Badge tone={d.visibility === "private" ? "neutral" : "info"}>
              {t(`dashboards.visibility.${d.visibility}`)}
              {d.unit_name && ` · ${d.unit_name}`}
            </Badge>
            {d.is_entity_default && <Badge tone="brand">{t("dashboards.entityDefault")}</Badge>}
            {d.archived_at && <Badge tone="warning">{t("dashboards.archived")}</Badge>}
            <span className="ms-auto flex flex-wrap gap-2">
              {editable && (
                <DialogSlot label={t("dashboards.actions.addWidget")}>
                  <AddWidgetForm id={d.id} catalogue={indicators} />
                </DialogSlot>
              )}
              <DialogSlot label={t("dashboards.settings")} icon={false} tone="secondary">
                <BoardActions board={d} units={units.map((u) => ({ value: u.id, label: u.name }))} />
              </DialogSlot>
            </span>
          </div>
          {d.widgets.length === 0 ? (
            <div className="card p-6 text-sm text-muted">{t("dashboards.noWidget")}</div>
          ) : (
            <SortableGrid
              boardId={d.id}
              editable={editable}
              items={d.widgets.map((w) => ({
                id: w.id,
                label: w.label,
                span: SPAN[w.width as 1 | 2 | 3 | 4] ?? "",
                node: <WidgetCard w={w} t={t} intl={intl} editable={editable} />,
              }))}
            />
          )}
        </div>
      </div>
    </>
  );
}
