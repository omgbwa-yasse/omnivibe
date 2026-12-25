"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { Member } from "@/lib/api";
import type { AssetRow } from "@/lib/helpdesk";

import { assetAction, createAsset } from "../actions";

/** A11 — the tag is given by the server (P02). Refused without manage_assets. */
export function AssetForm({ entityId, types }: { entityId: number; types: { value: number; label: string }[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createAsset, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="name" required label={t("helpdesk.asset.name")} error={err("name")} />
      <Select
        name="type_id"
        required
        placeholder="—"
        label={t("helpdesk.asset.type")}
        options={types}
        error={err("type_id")}
      />
      <Field name="serial_number" label={t("helpdesk.asset.serial")} />
      <Field name="hostname" label={t("helpdesk.asset.hostname")} />
      <Field name="location" label={t("helpdesk.asset.location")} />
      <Field name="warranty_until" type="date" label={t("helpdesk.asset.warranty")} />
      <button type="submit" className="btn-primary justify-center" disabled={pending}>
        {t("helpdesk.actions.create")}
      </button>
    </ActionForm>
  );
}

/** A12, A13 — the server refuses what the user may not do (403 shown in the alert). */
export function AssetActions({ asset, members }: { asset: AssetRow; members: Member[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(assetAction, {});
  if (members.length === 0) return null;
  return (
    <div className="flex flex-col gap-2">
      <FormAlert state={state} />
      <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2" noValidate>
        <input type="hidden" name="id" value={asset.id} />
        {asset.status !== "in_repair" && (
          <>
            <Select
              picker
              id={`user-${asset.id}`}
              name="user_id"
              label={t("helpdesk.asset.holder")}
              placeholder="—"
              className="w-48"
              options={members.map((m) => ({ value: m.id, label: m.name }))}
            />
            <button type="submit" name="action" value="assign" className="btn-secondary h-8 text-xs" disabled={pending}>
              {t("helpdesk.actions.assignAsset")}
            </button>
          </>
        )}
        {asset.status === "assigned" && (
          <button type="submit" name="action" value="return" className="btn-secondary h-8 text-xs" disabled={pending}>
            {t("helpdesk.actions.return")}
          </button>
        )}
        {asset.status === "in_repair" ? (
          <button type="submit" name="action" value="back" className="btn-secondary h-8 text-xs" disabled={pending}>
            {t("helpdesk.actions.backFromRepair")}
          </button>
        ) : (
          <button type="submit" name="action" value="repair" className="btn-secondary h-8 text-xs" disabled={pending}>
            {t("helpdesk.actions.repair")}
          </button>
        )}
      </ActionForm>
    </div>
  );
}
