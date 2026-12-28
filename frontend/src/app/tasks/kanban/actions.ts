"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

export type MoveResult = { ok: true; status: string } | { ok: false; message: string };

/** Drop of a card: the add-on calls the native task transitions (start, complete, reopen). */
export async function moveCard(task: string, to: string, before?: string, after?: string): Promise<MoveResult> {
  try {
    const r = await request<{ status: string }>("POST", "tasks_kanban_dnd/move", { task, to, before, after });
    revalidatePath("/tasks");
    return { ok: true, status: r.status };
  } catch (e) {
    const detail = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
    return { ok: false, message: detail ?? (e instanceof Error ? e.message : "Déplacement refusé.") };
  }
}
