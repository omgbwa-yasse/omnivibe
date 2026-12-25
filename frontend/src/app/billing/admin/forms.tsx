"use client";

import { useActionState } from "react";
import { Play, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { operatorAction, saveGateway } from "../actions";

export function GatewayForm({
  available,
  current,
}: {
  available: { code: string; label: string; credentials: string[] };
  current?: {
    id: number;
    name: string;
    is_active: boolean;
    test_mode: boolean;
    countries: string[];
    currencies: string[];
    has_secrets: boolean;
  };
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveGateway, {});
  const key = `${available.code}-${current?.id ?? "new"}`;
  return (
    <ActionForm action={action} state={state} className="grid gap-2 text-sm sm:grid-cols-3" noValidate>
      <div className="sm:col-span-3">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="gateway" value={available.code} />
      {current && <input type="hidden" name="id" value={current.id} />}
      <Field
        id={`${key}-name`}
        name="name"
        label={t("billing.admin.name")}
        defaultValue={current?.name ?? available.label}
      />
      <Field
        id={`${key}-cty`}
        name="countries"
        label={t("billing.admin.countries")}
        defaultValue={current?.countries.join(", ")}
        hint={t("billing.admin.allIfEmpty")}
      />
      <Field
        id={`${key}-cur`}
        name="currencies"
        label={t("billing.admin.currencies")}
        defaultValue={current?.currencies.join(", ")}
        hint={t("billing.admin.allIfEmpty")}
      />
      {available.credentials.map((c) => (
        <Field
          key={c}
          id={`${key}-${c}`}
          name={`secret:${c}`}
          label={c}
          type="password"
          autoComplete="off"
          placeholder={current?.has_secrets ? "••••••••" : ""}
        />
      ))}
      {available.code === "transfer" && (
        <Field
          id={`${key}-ins`}
          name="instructions"
          label={t("billing.admin.instructions")}
          className="sm:col-span-3"
        />
      )}
      <label className="flex items-center gap-2">
        <input type="checkbox" name="test_mode" defaultChecked={current?.test_mode ?? true} />{" "}
        {t("billing.admin.testMode")}
      </label>
      <label className="flex items-center gap-2">
        <input type="checkbox" name="is_active" defaultChecked={current?.is_active ?? false} />{" "}
        {t("billing.admin.active")}
      </label>
      <div>
        <button type="submit" className="btn-secondary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}

export function OperatorActions() {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(operatorAction, {});
  return (
    <form action={action} className="flex flex-wrap items-center gap-2">
      <button
        type="submit"
        name="action"
        value="run"
        className="btn-primary"
        disabled={pending}
        onClick={(e) => {
          if (!window.confirm(t("billing.admin.runConfirm"))) e.preventDefault();
        }}
      >
        <Play className="size-4" aria-hidden /> {t("billing.admin.run")}
      </button>
      <button type="submit" name="action" value="defaults" className="btn-secondary" disabled={pending}>
        {t("billing.admin.defaults")}
      </button>
      <FormAlert state={state} />
    </form>
  );
}

export function TransferForm({ invoiceId }: { invoiceId: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(operatorAction, {});
  return (
    <form action={action} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="action" value="transfer" />
      <input type="hidden" name="invoice" value={invoiceId} />
      <label className="sr-only" htmlFor={`ref-${invoiceId}`}>
        {t("billing.admin.reference")}
      </label>
      <input
        id={`ref-${invoiceId}`}
        name="reference"
        placeholder={t("billing.admin.reference")}
        className="input h-8 w-40"
      />
      <button type="submit" className="btn-secondary h-8" disabled={pending}>
        {t("billing.admin.recordTransfer")}
      </button>
      {state.error && <FormAlert state={state} />}
    </form>
  );
}
