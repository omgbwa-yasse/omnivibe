"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createEquipment } from "../actions";

/** A15 — the code is given by the server (P03, type prefix). */
export function EquipmentForm({
  entityId,
  types,
  sites,
}: {
  entityId: number;
  types: { value: number; label: string }[];
  sites: { value: string; label: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createEquipment, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="name" required label={t("maintenance.equipment.name")} error={err("name")} />
      <Select
        name="type_id"
        required
        placeholder="—"
        label={t("maintenance.equipment.type")}
        options={types}
        error={err("type_id")}
      />
      <Select
        name="site_id"
        required
        placeholder="—"
        label={t("maintenance.equipment.site")}
        options={sites}
        error={err("site_id")}
      />
      <Field name="manufacturer" label={t("maintenance.equipment.manufacturer")} />
      <Field name="model_ref" label={t("maintenance.equipment.model")} />
      <Field name="serial_number" label={t("maintenance.equipment.serial")} />
      <Field name="commissioned_on" type="date" label={t("maintenance.equipment.commissioned")} />
      <Field name="warranty_until" type="date" label={t("maintenance.equipment.warranty")} />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("maintenance.form.create")}
      </button>
    </ActionForm>
  );
}
