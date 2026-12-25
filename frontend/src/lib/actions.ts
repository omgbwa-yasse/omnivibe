import "server-only";

import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";

import { ApiForbiddenError, ApiResponseError, ApiUnauthorizedError, ApiValidationError } from "./outlet";

/** FormData → plain object; empty strings are kept so Django can report required fields. */
export function formObject(form: FormData, fields: string[]): Record<string, string | boolean> {
  const out: Record<string, string | boolean> = {};
  for (const f of fields) {
    const v = form.get(f);
    if (v !== null) out[f] = String(v).trim();
  }
  return out;
}

/** Maps an outlet-orm error to the form state shown in the form (field errors under each field). */
export async function toFormState(err: unknown): Promise<FormState> {
  const { t } = await getT();
  if (err instanceof ApiUnauthorizedError) redirect("/login");
  if (err instanceof ApiValidationError) {
    const fields = (err as unknown as { errors?: Record<string, string[]> }).errors;
    return { error: t("errors.fields"), fields };
  }
  if (err instanceof ApiForbiddenError) return { error: t("errors.forbidden") };
  if (err instanceof ApiResponseError && (err as unknown as { statusCode?: number }).statusCode === 409) {
    return { error: t("errors.transition") };
  }
  return { error: `${t("errors.generic")} ${err instanceof Error ? err.message : ""}`.trim() };
}
