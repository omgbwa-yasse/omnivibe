"use server";

import { revalidatePath } from "next/cache";

import { upload } from "@/lib/api";

export type ImportResult = { error?: string; ok?: string };

/** Import a terminal's export file (attlog.dat, TXT, CSV) — add-on attendance_biometric. */
export async function importLogs(_prev: ImportResult, form: FormData): Promise<ImportResult> {
  const device = String(form.get("device") ?? "");
  const entity = String(form.get("entity") ?? "");
  const file = form.get("file");
  if (!/^\d+$/.test(device) || !/^\d+$/.test(entity) || !(file instanceof File) || file.size === 0) {
    return { error: "Choisissez le fichier exporté de la pointeuse." };
  }
  const body = new FormData();
  body.set("file", file);
  body.set("entity", entity);
  try {
    const r = await upload<Record<string, number>>(`/attendance_biometric/devices/${device}/import`, body);
    revalidatePath("/attendance/devices");
    return {
      ok: `${r.lines} ligne(s) : ${r.ok ?? 0} pointage(s) créé(s), ${r.duplicate ?? 0} doublon(s), ${r.unknown ?? 0} badge(s) inconnu(s), ${r.refused ?? 0} refusé(s).`,
    };
  } catch (err) {
    const e = err as { message?: string; body?: { message?: string } };
    return { error: e?.body?.message ?? e?.message ?? "Erreur" };
  }
}
