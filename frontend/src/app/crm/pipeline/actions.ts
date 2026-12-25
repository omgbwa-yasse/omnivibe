"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

export type MoveResult = { error?: string };

function message(err: unknown): string {
  const e = err as { message?: string; body?: { message?: string; errors?: Record<string, string[]> } };
  const errors = e?.body?.errors;
  if (errors) return Object.values(errors).flat().join(" ");
  return e?.body?.message ?? e?.message ?? "Erreur";
}

/** F07 — move an opportunity to another open stage (drag and drop on the board). */
export async function moveCard(id: number, stageId: number): Promise<MoveResult> {
  try {
    await request("POST", `/crm/opportunities/${id}/move-stage`, { stage_id: stageId });
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath("/crm/pipeline");
  return {};
}

/** F09 — close an opportunity: won, or lost with its reason. */
export async function closeCard(
  id: number,
  outcome: "win" | "lose",
  reason = "",
  lostReasonId?: number,
): Promise<MoveResult> {
  try {
    await request(
      "POST",
      `/crm/opportunities/${id}/${outcome}`,
      outcome === "lose" ? { reason, lost_reason_id: lostReasonId } : {},
    );
  } catch (err) {
    return { error: message(err) };
  }
  revalidatePath("/crm/pipeline");
  return {};
}
