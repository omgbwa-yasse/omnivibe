"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createWorkOrder } from "../../actions";

export function WorkOrderForm({
  entityId,
  equipment,
  defaultEquipment,
}: {
  entityId: number;
  equipment: { value: string; label: string }[];
  defaultEquipment?: string;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createWorkOrder, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-4 p-4" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="title" label={t("maintenance.form.title")} required error={err("title")} />
      <Select
        name="kind"
        label={t("maintenance.form.kind")}
        options={(["corrective", "preventive", "regulatory", "improvement"] as const).map((k) => ({
          value: k,
          label: t(`maintenance.kind.${k}`),
        }))}
      />
      <Select
        picker
        name="equipment_id"
        label={t("maintenance.form.equipment")}
        placeholder="—"
        defaultValue={defaultEquipment ?? ""}
        options={equipment}
        error={err("equipment_id")}
      />
      <Select
        name="priority"
        label={t("maintenance.form.priority")}
        defaultValue="normal"
        options={(["low", "normal", "high", "urgent"] as const).map((p) => ({
          value: p,
          label: t(`maintenance.priority.${p}`),
        }))}
      />
      <Field name="due_on" type="date" label={t("maintenance.form.dueOn")} error={err("due_on")} />
      <TextArea name="description" label={t("maintenance.form.description")} />
      <button type="submit" className="btn-primary self-start" disabled={pending}>
        {t("maintenance.form.create")}
      </button>
    </ActionForm>
  );
}
