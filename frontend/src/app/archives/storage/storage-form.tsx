"use client";

import Link from "next/link";
import { useState } from "react";
import { useActionState } from "react";
import { CloudUpload, HardDrive, Plug, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { StorageState } from "@/lib/api";

import { activateLocalStorage, saveStorageSettings, testStorageConnection } from "../actions";

/** Settings of one storage provider. Secrets are write-only: a blank field keeps the stored value. */
export function StorageForm({ entityId, state }: { entityId: number; state: StorageState }) {
  const { t } = useT();
  const [formState, action, pending] = useActionState<FormState, FormData>(saveStorageSettings, {});
  const err = (f: string) => fieldError(formState, f);
  const providers = state.providers.filter((p) => p.name !== "local");
  const installed = providers.some((p) => p.name === state.active);
  const [selected, setSelected] = useState(installed ? state.active : (providers[0]?.name ?? ""));
  const provider = providers.find((p) => p.name === selected);
  const config = state.configs.find((c) => c.provider === selected);

  if (providers.length === 0) {
    return (
      <section className="card p-6" aria-labelledby="no-provider">
        <h2 id="no-provider" className="mb-2 font-medium">
          {t("archives.storage.title")}
        </h2>
        <p className="text-sm text-muted">{t("archives.storage.notInstalled")}</p>
      </section>
    );
  }

  return (
    <section className="card p-6" aria-labelledby="provider-heading">
      <h2 id="provider-heading" className="mb-3 font-medium">
        {t("archives.storage.configure")}
      </h2>
      <ActionForm action={action} state={formState} className="flex flex-col gap-4" noValidate>
        <FormAlert state={formState} />
        <input type="hidden" name="entity_id" value={entityId} />
        <Select
          name="provider"
          label={t("archives.storage.provider")}
          required
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
          options={providers.map((p) => ({ value: p.name, label: p.label }))}
        />
        {provider && (
          <>
            <div className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
              {provider.fields.map((f) => {
                const label = t(`archives.storage.field.${f.name}`, { defaultValue: f.name });
                const key = `${selected}.${f.name}`;
                const stored = config?.secrets_set.includes(f.name);
                if (f.secret) {
                  const hint = stored ? t("archives.storage.keepSecret") : undefined;
                  return f.kind === "textarea" ? (
                    <TextArea
                      key={key}
                      name={`sec_${f.name}`}
                      label={label}
                      required={f.required && !stored}
                      hint={hint}
                      className="sm:col-span-2"
                      error={err(f.name)}
                      autoComplete="off"
                    />
                  ) : (
                    <Field
                      key={key}
                      name={`sec_${f.name}`}
                      label={label}
                      type="password"
                      required={f.required && !stored}
                      hint={hint}
                      error={err(f.name)}
                      autoComplete="new-password"
                    />
                  );
                }
                return (
                  <Field
                    key={key}
                    name={`opt_${f.name}`}
                    label={label}
                    required={f.required}
                    type={f.kind === "number" ? "number" : "text"}
                    defaultValue={config?.options[f.name] ?? f.default}
                    error={err(f.name)}
                  />
                );
              })}
            </div>
            <p className="text-xs text-muted">{t("archives.storage.testOnSave")}</p>
            <div className="flex justify-end gap-2">
              <Link href="/archives/plan" className="btn-secondary">
                {t("common.cancel")}
              </Link>
              <button type="submit" className="btn-primary" disabled={pending}>
                <Save className="size-4" aria-hidden />{" "}
                {pending ? t("archives.storage.testing") : t("archives.storage.save")}
              </button>
            </div>
          </>
        )}
      </ActionForm>
    </section>
  );
}

/** Re-test the active provider and switch back to the local disk. */
export function StorageTools({ entityId, active }: { entityId: number; active: string }) {
  const { t } = useT();
  const [testState, testAction, testing] = useActionState<FormState, FormData>(testStorageConnection, {});
  const [localState, localAction, switching] = useActionState<FormState, FormData>(activateLocalStorage, {});

  return (
    <div className="flex flex-col gap-4 text-sm">
      <ActionForm action={testAction} state={testState} className="flex flex-col gap-2">
        <input type="hidden" name="entity_id" value={entityId} />
        <button type="submit" className="btn-secondary justify-center" disabled={testing}>
          <Plug className="size-4" aria-hidden /> {testing ? t("archives.storage.testing") : t("archives.storage.test")}
        </button>
        <FormAlert state={testState} />
      </ActionForm>
      {active !== "local" ? (
        <ActionForm action={localAction} state={localState} className="flex flex-col gap-2">
          <input type="hidden" name="entity_id" value={entityId} />
          <button type="submit" className="btn-secondary justify-center" disabled={switching}>
            <HardDrive className="size-4" aria-hidden /> {t("archives.storage.useLocal")}
          </button>
          <p className="text-xs text-muted">{t("archives.storage.useLocalHint")}</p>
          <FormAlert state={localState} />
        </ActionForm>
      ) : (
        <p className="flex items-center gap-2 text-muted">
          <CloudUpload className="size-4" aria-hidden /> {t("archives.storage.local")}
        </p>
      )}
    </div>
  );
}
