import type { Metadata } from "next";

import { ApiErrorState } from "@/components/ui";
import { currentEntity } from "@/lib/entity";
import { fetchSnapshot } from "@/lib/offline-actions";

import { AgentApp, type MfSnapshot } from "./agent-app";

export const metadata: Metadata = { title: "Collecte" };

/** Add-on microfinance_agent_app — the field collection agent, usable without network once opened. */
export default async function CollectPage() {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error="Aucune entité." />;
  const snapshot = await fetchSnapshot<MfSnapshot>("microfinance", entity.id);
  return <AgentApp entity={entity.id} initial={snapshot} />;
}
