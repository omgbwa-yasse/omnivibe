import type { Metadata } from "next";

import { ApiErrorState } from "@/components/ui";
import { currentEntity } from "@/lib/entity";
import { fetchSnapshot } from "@/lib/offline-actions";

import { DriverApp, type FleetSnapshot } from "./driver-app";

export const metadata: Metadata = { title: "Ma tournée" };

/** Add-on fleet_driver_app — the driver's round, usable without network once opened. */
export default async function DriverPage() {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error="Aucune entité." />;
  const snapshot = await fetchSnapshot<FleetSnapshot>("fleet", entity.id);
  return <DriverApp entity={entity.id} initial={snapshot} />;
}
