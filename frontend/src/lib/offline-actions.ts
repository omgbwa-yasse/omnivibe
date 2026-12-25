"use server";

import { request } from "@/lib/api";
import type { OfflineResult } from "@/lib/offline";

/** Add-on offline — the server side of the field apps. Django checks rights and rules on every operation. */
export async function fetchSnapshot<T>(app: string, entity: number): Promise<T | null> {
  try {
    return await request<T>("GET", `/offline/${app}/snapshot?entity=${entity}`);
  } catch {
    return null;
  }
}

export async function syncOffline(
  app: string,
  entity: number,
  device: string,
  operations: { id: string; kind: string; at: string; data: Record<string, unknown> }[],
): Promise<{ ok: true; results: OfflineResult[] } | { ok: false; error: string; network: boolean }> {
  try {
    const r = await request<{ results: OfflineResult[] }>("POST", `/offline/${app}/sync`, { entity, device, operations });
    return { ok: true, results: r.results };
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    return { ok: false, error: msg, network: err instanceof TypeError };
  }
}
