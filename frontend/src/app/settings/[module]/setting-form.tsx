"use client";

import { useActionState } from "react";
import { Lock, RotateCcw, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, type FormState } from "@/components/form";
import { Badge } from "@/components/badge";
import { useT } from "@/i18n/client";
import type { ConfigSetting } from "@/lib/api";

import { saveSetting } from "../actions";

const SOURCE_TONE = {
  default: "neutral",
  organisation: "info",
  entity: "brand",
  unit: "brand",
  user: "brand",
} as const;

function show(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

/** One parameter: value, where it comes from (inherited / overridden / imposed), edit and reset. */
export function SettingForm({ module, entityId, s }: { module: string; entityId: number; s: ConfigSetting }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveSetting, {});
  const id = `set-${s.code}`;
  const label = `${s.code} — ${s.label || s.key}`;
  const readOnly = !s.editable || s.locked;
  const hint = [
    s.help,
    s.min !== null || s.max !== null ? t("config.range", { min: s.min ?? "…", max: s.max ?? "…" }) : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <ActionForm
      action={action}
      state={state}
      className="flex flex-col gap-2 border-t border-line py-4 first:border-0"
      noValidate
    >
      <input type="hidden" name="module" value={module} />
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="key" value={s.key} />
      <input type="hidden" name="type" value={s.type} />
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <Badge tone={SOURCE_TONE[s.source] ?? "neutral"}>{t(`config.source.${s.source}`)}</Badge>
        {s.imposed && <Badge tone="warning">{t("config.imposed")}</Badge>}
        {s.locked && (
          <span className="inline-flex items-center gap-1 text-muted">
            <Lock className="size-3" aria-hidden /> {t("config.locked")}
          </span>
        )}
        <span className="text-muted">
          {t("config.default")} <span className="font-mono">{show(s.default)}</span>
        </span>
      </div>
      <FormAlert state={state} />
      {s.type === "boolean" ? (
        <label htmlFor={id} className="flex items-center gap-2 text-sm">
          <input id={id} name="value" type="checkbox" defaultChecked={Boolean(s.value)} disabled={readOnly} />
          <span className="font-medium">{label}</span>
        </label>
      ) : s.type === "choice" ? (
        <Select
          id={id}
          name="value"
          label={label}
          hint={hint}
          defaultValue={String(s.value ?? "")}
          disabled={readOnly}
          options={s.choices.map((c) => ({ value: c, label: c }))}
        />
      ) : (
        <Field
          id={id}
          name="value"
          label={label}
          hint={hint}
          defaultValue={show(s.value) === "—" ? "" : show(s.value)}
          type={s.type === "integer" || s.type === "decimal" || s.type === "duration" ? "number" : "text"}
          min={s.min ?? undefined}
          max={s.max ?? undefined}
          readOnly={readOnly}
        />
      )}
      {!readOnly && (
        <div className="flex justify-end gap-2">
          {s.overridden && (
            <button type="submit" name="intent" value="reset" className="btn-secondary" disabled={pending}>
              <RotateCcw className="size-4" aria-hidden /> {t("config.reset")}
            </button>
          )}
          <button type="submit" name="intent" value="save" className="btn-primary" disabled={pending}>
            <Save className="size-4" aria-hidden /> {t("config.save")}
          </button>
        </div>
      )}
    </ActionForm>
  );
}
