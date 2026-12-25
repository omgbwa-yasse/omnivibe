"use server";

import { revalidatePath } from "next/cache";

import { upload } from "@/lib/api";

export type Report = {
  ok: boolean;
  dry_run: boolean;
  errors: string[];
  warnings: string[];
  units?: number;
  created?: number | string[];
  creators_new?: string[];
  terms_new?: number;
  links?: number;
  records?: number;
  updated?: string[];
  relations?: number;
};
export type ImportState = { error?: string; report?: Report };

/** Import (or simulate) an EAD finding aid or EAC-CPF records — add-on historical_archives_ead. */
export async function importFile(_prev: ImportState, form: FormData): Promise<ImportState> {
  const kind = String(form.get("kind") ?? "");
  const entity = String(form.get("entity") ?? "");
  const parent = String(form.get("parent") ?? "");
  const file = form.get("file");
  if (!["ead", "eac"].includes(kind) || !/^\d+$/.test(entity) || !(file instanceof File) || file.size === 0) {
    return { error: "Choisissez un fichier XML." };
  }
  const body = new FormData();
  body.set("file", file);
  body.set("entity", entity);
  body.set("dry_run", form.get("dry_run") ? "1" : "0");
  if (kind === "ead" && /^\d+$/.test(parent)) body.set("parent", parent);
  try {
    const report = await upload<Report>(`/historical_archives_ead/import/${kind}`, body);
    revalidatePath("/historical-archives/standards");
    return { report };
  } catch (err) {
    const e = err as { message?: string; body?: { message?: string } };
    return { error: e?.body?.message ?? e?.message ?? "Erreur" };
  }
}
