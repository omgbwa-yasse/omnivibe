"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createTicket } from "./actions";

/** A01 — any employee opens a ticket; the priority comes from impact × urgency (RG03). */
export function TicketForm({
  entityId,
  categories,
  assets,
}: {
  entityId: number;
  categories: { value: number; label: string }[];
  assets: { value: string; label: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createTicket, {});
  const err = (f: string) => fieldError(state, f);
  const levels = (["low", "medium", "high"] as const).map((l) => ({ value: l, label: t(`helpdesk.level.${l}`) }));
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Select
        name="kind"
        label={t("helpdesk.form.kind")}
        options={[
          { value: "incident", label: t("helpdesk.kind.incident") },
          { value: "request", label: t("helpdesk.kind.request") },
        ]}
      />
      <Field name="title" required label={t("helpdesk.form.title")} error={err("title")} />
      <Select name="category_id" label={t("helpdesk.form.category")} placeholder="—" options={categories} />
      <TextArea name="description" label={t("helpdesk.form.description")} />
      <div className="grid grid-cols-2 gap-3">
        <Select name="impact" label={t("helpdesk.form.impact")} options={levels} hint={t("helpdesk.form.impactHint")} />
        <Select name="urgency" label={t("helpdesk.form.urgency")} options={levels} />
      </div>
      {assets.length > 0 && (
        <Select
          picker
          name="asset_id"
          label={t("helpdesk.form.asset")}
          placeholder="—"
          options={assets}
          error={err("asset_id")}
        />
      )}
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("helpdesk.form.send")}
      </button>
    </ActionForm>
  );
}
