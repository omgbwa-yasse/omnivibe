"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

export type AppDetail = { name: string; installed: boolean; records: number; required_by: string[] };
export type ActionResult = { ok: true; detail: AppDetail } | { ok: false; message: string };

const NAME = /^[a-z_]+$/;

async function call(name: string, run: (entity: number) => Promise<AppDetail>): Promise<ActionResult> {
  if (!NAME.test(name)) return { ok: false, message: "?" };
  try {
    const entity = await currentEntity();
    if (!entity) return { ok: false, message: "Aucune entité." };
    return { ok: true, detail: await run(entity.id) };
  } catch (error) {
    return { ok: false, message: error instanceof Error ? error.message : String(error) };
  }
}

/** One app with the number of records it holds (shown before switching it off). */
export async function appDetail(name: string): Promise<ActionResult> {
  return call(name, (e) => request<AppDetail>("GET", `/marketplace/${name}?entity=${e}`));
}

/** Install or switch off an app for the current entity; records are always kept. */
export async function setInstalled(name: string, install: boolean): Promise<ActionResult> {
  const result = await call(name, (e) =>
    request<AppDetail>("POST", `/marketplace/${name}/${install ? "install" : "uninstall"}`, { entity: e }),
  );
  if (result.ok) revalidatePath("/", "layout");
  return result;
}
