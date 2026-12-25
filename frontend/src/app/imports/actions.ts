"use server";

import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request, upload, type ImportJobRow, type ImportResult } from "@/lib/api";

/** A01 — upload and analyse the file, then go to the mapping step. */
export async function analyseFile(_prev: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  const body = new FormData();
  body.append("entity", String(form.get("entity_id") ?? ""));
  body.append("importer", String(form.get("importer") ?? ""));
  if (file instanceof File && file.size > 0) body.append("file", file, file.name);
  let id: number;
  try {
    id = (await upload<ImportJobRow>("/imports/analyse", body)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/imports/${id}`);
}

export type RunState = FormState & { result?: ImportResult };

/** A03 simulate / A04 import, with the columns chosen by the user. */
export async function runImport(_prev: RunState, form: FormData): Promise<RunState> {
  const id = String(form.get("job_id") ?? "");
  const mapping: Record<string, number | null> = {};
  for (const [key, value] of form.entries()) {
    if (key.startsWith("map:")) mapping[key.slice(4)] = value === "" ? null : Number(value);
  }
  const dryRun = form.get("mode") !== "import";
  try {
    const result = await request<ImportResult>("POST", `/imports/${encodeURIComponent(id)}/run`, {
      mapping,
      dry_run: dryRun,
    });
    return { result };
  } catch (err) {
    return toFormState(err);
  }
}
