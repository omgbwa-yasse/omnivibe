"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

/** F11 — read receipt of an announcement. */
export async function acknowledge(_prev: { error?: string }, form: FormData): Promise<{ error?: string }> {
  const id = Number(form.get("id"));
  if (!id) return { error: "Annonce inconnue" };
  try {
    await request("POST", `/communication/announcements/${id}/acknowledge`, {});
  } catch (err) {
    const e = err as { body?: { message?: string; errors?: Record<string, string[]> }; message?: string };
    return { error: e.body?.errors ? Object.values(e.body.errors).flat().join(" ") : (e.body?.message ?? e.message) };
  }
  revalidatePath("/communication/feed");
  return {};
}
