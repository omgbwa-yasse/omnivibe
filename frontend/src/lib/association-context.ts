import "server-only";

import { cookies } from "next/headers";

import { list, type Row } from "@/lib/apps";

export const ASSOCIATION_COOKIE = "omni_association";

export type AssociationOption = { id: number; name: string };

export async function listAssociations(entityId: number): Promise<AssociationOption[]> {
  const result = await list("associations/associations", {
    entity: entityId,
    limit: 200,
    ordering: "name",
  });
  return result.data.map((row: Row) => ({ id: Number(row.id), name: String(row.name ?? row._label ?? row.id) }));
}

export async function associationContext(entityId: number) {
  const [associations, jar] = await Promise.all([listAssociations(entityId), cookies()]);
  const stored = Number(jar.get(ASSOCIATION_COOKIE)?.value);
  const selectedId = associations.some((association) => association.id === stored) ? stored : null;
  return { associations, selectedId };
}
