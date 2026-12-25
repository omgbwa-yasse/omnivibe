"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { importConfig, saveConfigSetting, type ImportLine } from "@/lib/api";

/** Turn the form value into the parameter's type; Django validates it again. */
function typed(type: string, form: FormData): unknown {
  if (type === "boolean") return form.get("value") === "on";
  if (type === "multichoice") return form.getAll("value").map(String);
  const raw = String(form.get("value") ?? "");
  if ((type === "integer" || type === "duration") && /^-?\d+$/.test(raw.trim())) return Number(raw);
  return raw;
}

/** Save one parameter at the entity level, or go back to the inherited value. */
export async function saveSetting(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const moduleName = String(form.get("module") ?? "");
  const key = String(form.get("key") ?? "");
  const entity_id = Number(form.get("entity_id"));
  const reset = form.get("intent") === "reset";
  try {
    await saveConfigSetting(
      moduleName,
      reset ? { entity_id, key, reset: true } : { entity_id, key, value: typed(String(form.get("type")), form) },
    );
  } catch (err) {
    const state = await toFormState(err);
    const msg = state.fields?.[key]?.[0] ?? state.fields?.__all__?.[0];
    return msg ? { error: msg } : state;
  }
  refresh();
  return { ok: t(reset ? "config.resetDone" : "config.saved") };
}

export type ImportState = FormState & { lines?: ImportLine[]; dryRun?: boolean };

/** YAML import; "simulate" reports without writing anything. */
export async function importSettings(_prev: ImportState, form: FormData): Promise<ImportState> {
  const { t } = await getT();
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: t("config.import.choose") };
  if (file.size > 256 * 1024) return { error: t("config.import.tooBig") };
  const dryRun = form.get("intent") !== "apply";
  try {
    const result = await importConfig(Number(form.get("entity_id")), await file.text(), dryRun);
    if (!dryRun && result.applied) refresh();
    const failed = result.lines.some((l) => !l.ok);
    return {
      lines: result.lines,
      dryRun,
      ...(failed
        ? { error: t("config.import.failed") }
        : { ok: t(dryRun ? "config.import.simulated" : "config.import.applied") }),
    };
  } catch (err) {
    return toFormState(err);
  }
}
