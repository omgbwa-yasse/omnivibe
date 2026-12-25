import type { Metadata } from "next";

import { ApiErrorState } from "@/components/ui";
import { NoEntity, currentEntity } from "@/lib/entity";
import { fetchSnapshot } from "@/lib/offline-actions";

import { Till, type PosSnapshot } from "./till";

export const metadata: Metadata = { title: "Caisse" };

/** Add-on pos_offline — the till. The page works without network once opened (service worker + local copy). */
export default async function TillPage() {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new NoEntity().message || "Aucune entité."} />;
  const snapshot = await fetchSnapshot<PosSnapshot>("pos", entity.id);
  return <Till entity={entity.id} initial={snapshot} />;
}
