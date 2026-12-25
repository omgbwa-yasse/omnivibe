"use client";

import Link from "next/link";
import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, Field, FormAlert, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createEntity } from "./actions";

export function EntityForm() {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createEntity, {});
  const err = (f: string) => fieldError(state, f);

  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <h1 className="text-2xl font-medium">{t("entities.form.title")}</h1>
      <FormAlert state={state} />
      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field name="name" label={t("entities.form.name")} required placeholder="Agence Douala" error={err("name")} />
        <Field name="organisation_name" label={t("entities.form.organization")} error={err("organisation")} />
        <Field
          name="country"
          label={t("entities.form.country")}
          required
          maxLength={2}
          placeholder="CM"
          error={err("country")}
        />
        <Field
          name="currency"
          label={t("entities.form.currency")}
          required
          maxLength={3}
          placeholder="XAF"
          error={err("currency")}
        />
        <Field name="country_pack" label={t("entities.form.pack")} placeholder="pack_cm" error={err("country_pack")} />
      </div>
      <div className="flex justify-end gap-2">
        <Link href="/entities" className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {pending ? t("common.saving") : t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
