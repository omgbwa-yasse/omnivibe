"use client";

import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, FormAlert, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ReferenceRow } from "@/lib/api";

import { saveReference } from "../actions";

/** One unit of measure or category: code, French and English labels, active. */
export function ReferenceForm({
  entityId,
  kind,
  row,
}: {
  entityId: number;
  kind: "units" | "categories";
  row?: ReferenceRow;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveReference, {});
  const key = `${kind}-${row?.id ?? "new"}`;
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2 text-sm" noValidate>
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="kind" value={kind} />
      {row && <input type="hidden" name="id" value={row.id} />}
      <label className="flex flex-col" htmlFor={`${key}-code`}>
        {t("products.col.code")}
        <input
          id={`${key}-code`}
          name="code"
          defaultValue={row?.code}
          required
          className="input h-8 w-24"
          aria-invalid={err("code") ? true : undefined}
        />
      </label>
      <label className="flex flex-col" htmlFor={`${key}-fr`}>
        {t("products.settings.labelFr")}
        <input
          id={`${key}-fr`}
          name="label_fr"
          defaultValue={row?.labels.fr}
          required
          className="input h-8 w-40"
          aria-invalid={err("label_fr") ? true : undefined}
        />
      </label>
      <label className="flex flex-col" htmlFor={`${key}-en`}>
        {t("products.settings.labelEn")}
        <input id={`${key}-en`} name="label_en" defaultValue={row?.labels.en} className="input h-8 w-40" />
      </label>
      <label className="flex items-center gap-1 pb-1.5" htmlFor={`${key}-active`}>
        <input id={`${key}-active`} name="is_active" type="checkbox" defaultChecked={row ? row.is_active : true} />
        {t("products.settings.active")}
      </label>
      <button type="submit" className="btn-secondary h-8" disabled={pending} aria-label={t("common.save")}>
        <Save className="size-4" aria-hidden />
      </button>
      {row?.in_use && <span className="pb-1.5 text-muted">{t("products.settings.inUse")}</span>}
      {(state.error || state.ok) && (
        <div className="basis-full">
          <FormAlert state={state} />
        </div>
      )}
      {(err("code") || err("label_fr")) && (
        <span className="basis-full text-danger-text">{[err("code"), err("label_fr")].filter(Boolean).join(" ")}</span>
      )}
    </ActionForm>
  );
}
