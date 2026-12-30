"use server";

import { modulesFor } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

/** Modules and add-ons enabled for the current entity (add-on screens of the module menus). */
export async function enabledAddons(): Promise<string[]> {
  try {
    const entity = await currentEntity();
    if (!entity) return [];
    return (await modulesFor(entity.id)).filter((m) => m.enabled !== false).map((m) => m.name);
  } catch {
    return [];
  }
}
