"use server";

import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

/** Side menu counters (docs/menu-lateral.md): `total` of each declared list query, for the current entity.
 *  Only API list paths are accepted; a failing query simply shows no counter. */
export async function sideCounts(paths: string[]): Promise<Record<string, number>> {
  const entity = await currentEntity().catch(() => null);
  if (!entity) return {};
  const ok = paths.filter((p) => /^\/[a-z0-9_\-/]+(\?[\w=&%.\-,]*)?$/i.test(p)).slice(0, 8);
  const out: Record<string, number> = {};
  await Promise.all(
    ok.map(async (p) => {
      const sep = p.includes("?") ? "&" : "?";
      try {
        const r = await request<{ total?: number }>("GET", `${p}${sep}entity=${entity.id}&limit=1`);
        if (typeof r.total === "number") out[p] = r.total;
      } catch {}
    }),
  );
  return out;
}
