"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createRequest, triageRequest } from "../actions";

/** A01 — signal a failure (any employee with maintenance.request). */
export function RequestForm({
  entityId,
  equipment,
}: {
  entityId: number;
  equipment: { value: string; label: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createRequest, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Select
        picker
        name="equipment_id"
        label={t("maintenance.form.equipment")}
        placeholder="—"
        options={equipment}
        error={err("equipment_id")}
      />
      <TextArea name="description" required label={t("maintenance.form.problem")} error={err("description")} />
      <Select
        name="urgency"
        label={t("maintenance.form.urgency")}
        defaultValue="normal"
        options={(["low", "normal", "high", "stopped"] as const).map((u) => ({
          value: u,
          label: t(`maintenance.urgency.${u}`),
        }))}
      />
      <input type="hidden" name="detection" value="operation" />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("maintenance.request.send")}
      </button>
    </ActionForm>
  );
}

/** A02 / A03 — accept (creates the corrective order) or reject with a reason. */
export function TriageButtons({ id }: { id: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(triageRequest, {});
  return (
    <div className="flex flex-col gap-2">
      <FormAlert state={state} />
      <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2" noValidate>
        <input type="hidden" name="id" value={id} />
        <button type="submit" name="action" value="accept" className="btn-primary h-8 text-xs" disabled={pending}>
          {t("maintenance.request.accept")}
        </button>
        <Field
          id={`reason-${id}`}
          name="reason"
          label={t("maintenance.form.reason")}
          className="w-48"
          error={fieldError(state, "reason")}
        />
        <button type="submit" name="action" value="reject" className="btn-secondary h-8 text-xs" disabled={pending}>
          {t("maintenance.request.reject")}
        </button>
      </ActionForm>
    </div>
  );
}
