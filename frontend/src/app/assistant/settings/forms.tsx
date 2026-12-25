"use client";

import { useActionState } from "react";
import { Plug, Plus, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { AiAdmin, AiProviderRow } from "@/lib/api";

import { addModel, saveProfile, saveProvider, testProvider } from "../actions";

export function ProviderForm({ entityId, drivers }: { entityId: number; drivers: AiAdmin["drivers"] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveProvider, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="name" label={t("ai.admin.name")} required error={err("name")} />
      <Select
        name="driver"
        label={t("ai.admin.driver")}
        options={drivers.map((d) => ({ value: d.code, label: d.label }))}
      />
      <Field
        name="base_url"
        label={t("ai.admin.baseUrl")}
        required
        type="url"
        hint={t("ai.admin.baseUrlHint")}
        error={err("base_url")}
      />
      <Field
        name="api_key"
        label={t("ai.admin.apiKey")}
        type="password"
        autoComplete="off"
        hint={t("ai.admin.apiKeyHint")}
      />
      <label className="flex items-center gap-2 text-sm sm:col-span-2">
        <input type="checkbox" name="is_local" /> {t("ai.admin.isLocal")}
      </label>
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {t("ai.admin.addProvider")}
        </button>
      </div>
    </ActionForm>
  );
}

export function ProviderActions({ provider }: { provider: AiProviderRow }) {
  const { t } = useT();
  const [state, test, testing] = useActionState<FormState, FormData>(testProvider, {});
  const [mstate, add, adding] = useActionState<FormState, FormData>(addModel, {});
  return (
    <div className="flex flex-col gap-3">
      <form action={test} className="flex flex-col gap-2">
        <input type="hidden" name="provider" value={provider.id} />
        <div>
          <button type="submit" className="btn-secondary" disabled={testing}>
            <Plug className="size-4" aria-hidden /> {t("ai.admin.test")}
          </button>
        </div>
        <FormAlert state={state} />
      </form>
      <ActionForm action={add} state={mstate} className="flex flex-wrap items-end gap-2 text-sm">
        <input type="hidden" name="provider" value={provider.id} />
        <Field name="model_id" id={`m-${provider.id}`} label={t("ai.admin.modelId")} required className="w-48" />
        <Field
          name="input_price"
          id={`pi-${provider.id}`}
          label={t("ai.admin.inPrice")}
          inputMode="decimal"
          className="w-28"
        />
        <Field
          name="output_price"
          id={`po-${provider.id}`}
          label={t("ai.admin.outPrice")}
          inputMode="decimal"
          className="w-28"
        />
        <Field
          name="currency"
          id={`cu-${provider.id}`}
          label={t("ai.admin.currency")}
          defaultValue="USD"
          maxLength={3}
          className="w-20"
        />
        <label className="flex items-center gap-1 pb-2">
          <input type="checkbox" name="supports_tools" /> {t("ai.admin.tools")}
        </label>
        <button type="submit" className="btn-secondary" disabled={adding}>
          <Plus className="size-4" aria-hidden /> {t("ai.admin.addModel")}
        </button>
        <div className="basis-full">
          <FormAlert state={mstate} />
        </div>
      </ActionForm>
    </div>
  );
}

export function ProfileForm({
  entityId,
  profile,
  models,
}: {
  entityId: number;
  profile: AiAdmin["profiles"][number];
  models: { value: number; label: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveProfile, {});
  const options = [{ value: "", label: "—" }, ...models];
  return (
    <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2 text-sm">
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="code" value={profile.code} />
      <span className="w-32 pb-2 font-medium">{profile.label}</span>
      <Select
        id={`pm-${profile.code}`}
        name="model_id"
        label={t("ai.admin.model")}
        defaultValue={profile.model_id ?? ""}
        options={options}
      />
      <Select
        id={`pf-${profile.code}`}
        name="fallback_id"
        label={t("ai.admin.fallback")}
        defaultValue={profile.fallback_id ?? ""}
        options={options}
      />
      <label className="flex items-center gap-1 pb-2">
        <input type="checkbox" name="tools_enabled" defaultChecked={profile.tools_enabled} /> {t("ai.admin.tools")}
      </label>
      <button type="submit" className="btn-secondary" disabled={pending} aria-label={t("common.save")}>
        <Save className="size-4" aria-hidden />
      </button>
      {(state.ok || state.error) && (
        <div className="basis-full">
          <FormAlert state={state} />
        </div>
      )}
    </ActionForm>
  );
}
