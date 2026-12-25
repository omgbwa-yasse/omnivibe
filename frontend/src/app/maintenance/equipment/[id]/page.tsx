import type { Metadata } from "next";
import Link from "next/link";
import { Plus } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { formatDate, formatDateTime } from "@/lib/labels";
import {
  EQUIPMENT_TONE,
  STATUS_TONE,
  equipment,
  equipmentHistory,
  type EquipmentDetail,
  type WorkOrderRow,
} from "@/lib/maintenance";

import { ReadingForm } from "./reading-form";

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const eq = await equipment(id).catch(() => null);
  return { title: eq ? `${eq.code} ${eq.name}` : (await getT()).t("maintenance.title") };
}

/** Equipment sheet: identity, meters (F04), work order history. */
export default async function EquipmentSheet({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let eq: EquipmentDetail;
  let hist: { work_orders: WorkOrderRow[] };
  try {
    [eq, hist] = await Promise.all([equipment(id), equipmentHistory(id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const rows: [string, React.ReactNode][] = [
    [t("maintenance.equipment.type"), eq.type_label],
    [t("maintenance.equipment.site"), `${eq.site_name}${eq.location_name ? ` / ${eq.location_name}` : ""}`],
    [t("maintenance.equipment.criticality"), eq.criticality],
    [t("maintenance.equipment.manufacturer"), eq.manufacturer || "—"],
    [t("maintenance.equipment.model"), eq.model_ref || "—"],
    [t("maintenance.equipment.serial"), eq.serial_number || "—"],
    [t("maintenance.equipment.commissioned"), formatDate(eq.commissioned_on, intl)],
    [t("maintenance.equipment.warranty"), formatDate(eq.warranty_until, intl)],
  ];
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("maintenance.title"), href: "/maintenance" },
          { label: t("maintenance.tabs.equipment"), href: "/maintenance/equipment" },
          { label: eq.code },
        ]}
        actions={
          eq.status !== "scrapped" && (
            <Link href={`/maintenance/work-orders/new?equipment=${eq.id}`} className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("maintenance.wo.new")}
            </Link>
          )
        }
      />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        <section className="card p-4">
          <div className="flex items-start justify-between gap-2">
            <h1 className="text-lg font-semibold">
              <span className="font-mono">{eq.code}</span> · {eq.name}
            </h1>
            <Badge tone={EQUIPMENT_TONE[eq.status]}>{t(`maintenance.equipment.status.${eq.status}`)}</Badge>
          </div>
          {eq.status_reason && <p className="mt-1 text-sm text-muted">{eq.status_reason}</p>}
          <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
            {rows.map(([k, v]) => (
              <div key={k}>
                <dt className="text-muted">{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </section>
        <section className="card p-4" aria-labelledby="meters">
          <h2 id="meters" className="mb-2 font-medium">
            {t("maintenance.meters")}
          </h2>
          {eq.meters.length === 0 ? (
            <p className="text-sm text-muted">{t("maintenance.noMeter")}</p>
          ) : (
            eq.meters.map((m) => (
              <div key={m.id} className="mb-3">
                <p className="text-sm">
                  {m.name} :{" "}
                  <span className="font-semibold tabular-nums">{Number(m.current_value).toLocaleString(intl)}</span>{" "}
                  {m.unit}
                  {m.last_read_at && <span className="text-muted"> · {formatDateTime(m.last_read_at, intl)}</span>}
                </p>
                {eq.status !== "scrapped" && <ReadingForm equipmentId={eq.id} meterId={m.id} />}
              </div>
            ))
          )}
        </section>
        <section className="card p-4 lg:col-span-2" aria-labelledby="hist">
          <h2 id="hist" className="mb-2 font-medium">
            {t("maintenance.history")}
          </h2>
          <ul className="divide-y divide-line text-sm">
            {hist.work_orders.map((wo) => (
              <li key={wo.id} className="flex items-center justify-between py-2">
                <Link href={`/maintenance/work-orders/${wo.id}`} className="text-brand hover:underline">
                  <span className="font-mono">{wo.number}</span> · {wo.title}
                </Link>
                <Badge tone={STATUS_TONE[wo.status]}>{t(`maintenance.status.${wo.status}`)}</Badge>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
