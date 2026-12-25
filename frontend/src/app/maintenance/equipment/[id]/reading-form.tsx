"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { recordReading } from "../../actions";

/** A14 — a new meter reading (RG06: increasing when P10 is on). */
export function ReadingForm({ equipmentId, meterId }: { equipmentId: string; meterId: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(recordReading, {});
  return (
    <ActionForm action={action} state={state} className="mt-1 flex flex-col gap-2" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="equipment_id" value={equipmentId} />
      <input type="hidden" name="meter_id" value={meterId} />
      <div className="flex items-end gap-2">
        <Field
          id={`v-${meterId}`}
          name="value"
          type="number"
          step="0.01"
          label={t("maintenance.reading")}
          className="flex-1"
          error={fieldError(state, "value")}
        />
        <button type="submit" className="btn-secondary" disabled={pending}>
          {t("maintenance.actions.record")}
        </button>
      </div>
    </ActionForm>
  );
}
