"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { IndicatorRow } from "@/lib/dashboards";

import { alertAction, createAlert } from "../actions";

/** A07 — refused without dashboards.alerts or the indicator's right. */
export function AlertForm({ entityId, catalogue }: { entityId: number; catalogue: IndicatorRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createAlert, {});
  const err = (f: string) => fieldError(state, f);
  if (catalogue.length === 0) return <p className="text-sm text-muted">{t("dashboards.noIndicator")}</p>;
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Select
        name="indicator"
        label={t("dashboards.form.indicator")}
        options={catalogue.map((i) => ({ value: i.code, label: i.label }))}
        error={err("indicator")}
      />
      <div className="grid grid-cols-2 gap-3">
        <Select
          name="operator"
          label={t("dashboards.alert.operator")}
          options={[
            { value: "gt", label: ">" },
            { value: "gte", label: "≥" },
            { value: "lt", label: "<" },
            { value: "lte", label: "≤" },
          ]}
        />
        <Field
          name="threshold"
          type="number"
          step="any"
          required
          label={t("dashboards.alert.threshold")}
          error={err("threshold")}
        />
      </div>
      <Select
        name="period"
        label={t("dashboards.form.period")}
        options={(["today", "7d", "30d", "month", "quarter", "year"] as const).map((p) => ({
          value: p,
          label: t(`dashboards.period.${p}`),
        }))}
      />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("dashboards.actions.create")}
      </button>
    </ActionForm>
  );
}

export function AlertRowActions({ id, active }: { id: string; active: boolean }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(alertAction, {});
  return (
    <form action={action} className="flex items-center gap-1">
      <input type="hidden" name="id" value={id} />
      {state.error && <span className="text-xs text-danger-text">{state.error}</span>}
      <button
        type="submit"
        name="action"
        value={active ? "pause" : "resume"}
        className="btn-secondary h-8 text-xs"
        disabled={pending}
      >
        {t(active ? "dashboards.alert.pause" : "dashboards.alert.resume")}
      </button>
      <button
        type="submit"
        name="action"
        value="delete"
        className="btn-secondary h-8 text-xs text-danger-text"
        disabled={pending}
      >
        {t("dashboards.actions.delete")}
      </button>
    </form>
  );
}
