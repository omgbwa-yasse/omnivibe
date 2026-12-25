import "server-only";

import { cookies } from "next/headers";

import { Entity, type EntityRow } from "./api";

export const ENTITY_COOKIE = "omni_entity";

/** Thrown inside data-loading try blocks when the user has access to no entity. */
export class NoEntity extends Error {}

/**
 * Current entity (spec §13: data is isolated per entity). Stored in a cookie set by the
 * entity switcher; falls back to the first entity so a fresh install works at once.
 * Django re-checks scope on every request, the cookie only picks the default filter.
 */
export async function currentEntity(): Promise<EntityRow | null> {
  const id = Number((await cookies()).get(ENTITY_COOKIE)?.value);
  const rows = (await Entity.query().orderBy("id", "asc").limit(200).get()).map((e) => e.toJSON() as EntityRow);
  return rows.find((e) => e.id === id) ?? rows[0] ?? null;
}

export async function listEntities(): Promise<EntityRow[]> {
  return (await Entity.query().orderBy("name", "asc").limit(200).get()).map((e) => e.toJSON() as EntityRow);
}
