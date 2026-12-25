"use client";

import { useActionState } from "react";
import { Download, Plus } from "lucide-react";

import { ActionForm, Field, FormAlert, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import { createModule, installPackage, packageAction } from "./actions";

export function NewModuleForm({ entityId }: { entityId: number }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(createModule, {});
  return (
    <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <Field name="name" label={t("studio.moduleName")} required />
      <Field name="code" label={t("studio.code")} required hint={t("studio.codeHint")} />
      <Field name="description" label={t("studio.description")} className="sm:col-span-2" />
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {t("studio.create")}
        </button>
      </div>
    </ActionForm>
  );
}

export function InstallForm({ entityId, packageId }: { entityId: number; packageId?: number }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(installPackage, {});
  return (
    <form action={action} className="flex flex-wrap items-center gap-2 text-sm">
      <input type="hidden" name="entity_id" value={entityId} />
      {packageId ? (
        <input type="hidden" name="package" value={packageId} />
      ) : (
        <>
          <label htmlFor="pkg-file" className="sr-only">
            {t("studio.packageFile")}
          </label>
          <input id="pkg-file" name="file" type="file" accept=".json,application/json" className="input" required />
        </>
      )}
      <button type="submit" className="btn-secondary" disabled={pending}>
        <Download className="size-4" aria-hidden /> {t("studio.install")}
      </button>
      {state.error && <FormAlert state={state} />}
    </form>
  );
}

export function ModerationForm({ packageId }: { packageId: number }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(packageAction, {});
  return (
    <form action={action} className="flex flex-wrap items-center gap-2 text-sm">
      <input type="hidden" name="package" value={packageId} />
      <label htmlFor={`c-${packageId}`} className="sr-only">
        {t("studio.comment")}
      </label>
      <input id={`c-${packageId}`} name="comment" placeholder={t("studio.comment")} className="input h-8 w-56" />
      <button type="submit" name="action" value="approve" className="btn-primary h-8" disabled={pending}>
        {t("studio.approve")}
      </button>
      <button
        type="submit"
        name="action"
        value="reject"
        className="btn-secondary h-8 text-danger"
        disabled={pending}
        onClick={(e) => {
          if (!window.confirm(t("studio.rejectConfirm"))) e.preventDefault();
        }}
      >
        {t("studio.reject")}
      </button>
      {state.error && <FormAlert state={state} />}
    </form>
  );
}
