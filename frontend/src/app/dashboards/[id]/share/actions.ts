"use server";

import { revalidatePath } from "next/cache";

import { request } from "@/lib/api";

export type ShareResult = { error?: string; url?: string };

/** Creates a sharing link; the secret is shown once and never stored in clear. */
export async function createLink(_prev: ShareResult, form: FormData): Promise<ShareResult> {
  const id = String(form.get("id") ?? "");
  if (!/^[0-9a-f-]{36}$/.test(id)) return { error: "Tableau de bord inconnu." };
  try {
    const r = await request<{ token: string }>("POST", `/dashboards_share/dashboards/${id}/links`, {
      days: Number(form.get("days") ?? 7),
      label: String(form.get("label") ?? ""),
    });
    revalidatePath(`/dashboards/${id}/share`);
    return { url: `/partage/${r.token}` };
  } catch (err) {
    const e = err as { body?: { message?: string; errors?: Record<string, string[]> } };
    return {
      error:
        Object.values(e.body?.errors ?? {})
          .flat()
          .join(" ") ||
        e.body?.message ||
        "Erreur",
    };
  }
}
