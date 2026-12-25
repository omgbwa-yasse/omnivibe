"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { Member } from "@/lib/api";

import { assignSeat, createLicense } from "../actions";

/** A14 — new licence. */
export function LicenseForm({ entityId }: { entityId: number }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createLicense, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="software_name" required label={t("helpdesk.license.software")} error={err("software_name")} />
      <Field name="publisher" label={t("helpdesk.license.publisher")} />
      <Select
        name="kind"
        label={t("helpdesk.license.kindLabel")}
        options={(["per_user", "per_device", "site"] as const).map((k) => ({
          value: k,
          label: t(`helpdesk.license.kind.${k}`),
        }))}
      />
      <Field
        name="seats"
        type="number"
        min={1}
        defaultValue={1}
        label={t("helpdesk.license.seats")}
        error={err("seats")}
      />
      <Field name="license_key" label={t("helpdesk.license.key")} autoComplete="off" />
      <Field name="expires_on" type="date" label={t("helpdesk.license.expires")} error={err("expires_on")} />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("helpdesk.actions.create")}
      </button>
    </ActionForm>
  );
}

/** A15 — give a seat to a person (RG12: refused when all seats are used). */
export function SeatForm({ id, members }: { id: string; members: Member[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(assignSeat, {});
  return (
    <div className="flex flex-col gap-2">
      <FormAlert state={state} />
      <ActionForm action={action} state={state} className="flex items-end gap-2" noValidate>
        <input type="hidden" name="id" value={id} />
        <Select
          picker
          id={`seat-${id}`}
          name="user_id"
          label={t("helpdesk.license.giveTo")}
          placeholder="—"
          className="w-56"
          options={members.map((m) => ({ value: m.id, label: m.name }))}
        />
        <button type="submit" className="btn-secondary h-8 text-xs" disabled={pending}>
          {t("helpdesk.actions.giveSeat")}
        </button>
      </ActionForm>
    </div>
  );
}
