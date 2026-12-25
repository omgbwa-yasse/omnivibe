"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createDashboard } from "./actions";

/** A01 — new private dashboard. */
export function CreateDashboard({ entityId }: { entityId: number }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createDashboard, {});
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="name" required label={t("dashboards.form.name")} error={fieldError(state, "name")} />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("dashboards.actions.create")}
      </button>
    </ActionForm>
  );
}
