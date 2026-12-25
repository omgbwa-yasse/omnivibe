import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { NoEntity, currentEntity } from "@/lib/entity";
import { equipmentList } from "@/lib/maintenance";

import { WorkOrderForm } from "./work-order-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("maintenance.wo.new") };
}

/** A18 — create a work order (draft). */
export default async function NewWorkOrderPage({ searchParams }: { searchParams: Promise<{ equipment?: string }> }) {
  const sp = await searchParams;
  const { t } = await getT();
  let entityId: number;
  let options: { value: string; label: string }[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    options = (await equipmentList({ entity: entity.id, limit: 200 })).data.map((e) => ({
      value: e.id,
      label: `${e.code} ${e.name}`,
    }));
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("maintenance.title"), href: "/maintenance" }, { label: t("maintenance.wo.new") }]}
      />
      <div className="mx-auto max-w-2xl p-4">
        <WorkOrderForm entityId={entityId} equipment={options} defaultEquipment={sp.equipment} />
      </div>
    </>
  );
}
