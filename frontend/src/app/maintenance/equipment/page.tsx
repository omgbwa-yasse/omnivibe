import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { EQUIPMENT_TONE, equipmentList, references, sites, type EquipmentRow } from "@/lib/maintenance";

import { MaintenanceTabs } from "../tabs";
import { EquipmentForm } from "./equipment-form";
import { DialogSlot } from "@/components/dialog-slot";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("maintenance.tabs.equipment") };
}

/** F02 — equipment register (site, type, status, criticality) and creation. */
export default async function EquipmentPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; status?: string }>;
}) {
  const sp = await searchParams;
  const { t } = await getT();
  let rows: EquipmentRow[] = [];
  let entityId = 0;
  let types: { value: number; label: string }[] = [];
  let siteOptions: { value: string; label: string }[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    rows = (await equipmentList({ entity: entity.id, q: sp.q, status: sp.status, limit: 200 })).data;
    const [refs, siteList] = await Promise.all([references(entity.id), sites(entity.id)]);
    entityId = entity.id;
    types = refs["equipment-types"].filter((x) => x.is_active).map((x) => ({ value: x.id, label: x.label }));
    siteOptions = siteList.data.map((s) => ({ value: s.id, label: s.name }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("maintenance.title"), href: "/maintenance" }, { label: t("maintenance.tabs.equipment") }]}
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
      <MaintenanceTabs current="equipment" />
      <div className="flex justify-end px-4 pt-4">
        <DialogSlot label={t("maintenance.equipment.new")}>
          <EquipmentForm entityId={entityId} types={types} sites={siteOptions} />
        </DialogSlot>
      </div>
      <div className="grid gap-4 p-4">
        {rows.length === 0 ? (
          <div className="card h-fit">
            <EmptyState title={t("maintenance.equipment.empty")} />
          </div>
        ) : (
          <div className="card h-fit overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="px-3 py-2">{t("maintenance.equipment.code")}</th>
                  <th className="px-3 py-2">{t("maintenance.equipment.name")}</th>
                  <th className="px-3 py-2">{t("maintenance.equipment.type")}</th>
                  <th className="px-3 py-2">{t("maintenance.equipment.site")}</th>
                  <th className="px-3 py-2">{t("maintenance.equipment.criticality")}</th>
                  <th className="px-3 py-2">{t("maintenance.state")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((e) => (
                  <tr key={e.id}>
                    <td className="px-3 py-2 font-mono">
                      <Link href={`/maintenance/equipment/${e.id}`} className="text-brand hover:underline">
                        {e.code}
                      </Link>
                    </td>
                    <td className="px-3 py-2">{e.name}</td>
                    <td className="px-3 py-2">{e.type_label}</td>
                    <td className="px-3 py-2">
                      {e.site_name}
                      {e.location_name ? ` / ${e.location_name}` : ""}
                    </td>
                    <td className="px-3 py-2">{e.criticality}</td>
                    <td className="px-3 py-2">
                      <Badge tone={EQUIPMENT_TONE[e.status]}>{t(`maintenance.equipment.status.${e.status}`)}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
