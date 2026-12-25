"use client";

import { useActionState } from "react";

import { FormDialog, useDialogForm } from "@/components/form-dialog";
import { ActionForm, FormAlert, type FormState } from "@/components/form";
import { DESTRUCTIVE } from "@/components/confirm-button";
import { useT } from "@/i18n/client";

import { submitAudit, uploadAuditDocument } from "./actions";

/** Generic form of module 118: posts its fields to `/internal-audit/{path}` (see actions.ts). */
export function AuditForm({
  path,
  label,
  method,
  bools,
  redirectTo,
  primary,
  inline,
  confirm,
  children,
}: {
  path: string;
  label: string;
  method?: "PATCH" | "DELETE";
  bools?: string[];
  redirectTo?: boolean;
  primary?: boolean;
  inline?: boolean;
  confirm?: string;
  children?: React.ReactNode;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(submitAudit, {});
  const dialog = useDialogForm(!inline && !!children);
  const form = (
    <ActionForm
      action={action}
      state={state}
      noValidate
      className={inline ? "flex flex-wrap items-end gap-2" : "flex flex-col gap-3"}
      onSubmitCapture={(e) => {
        const ask = confirm ?? (typeof label === "string" && DESTRUCTIVE.test(label) ? `${label} ?` : undefined);
        if (ask && !window.confirm(ask)) e.preventDefault();
      }}
    >
      {inline ? (
        (state.error || state.fields) && (
          <span role="alert" className="w-full text-xs text-danger">
            {Object.values(state.fields ?? {})[0]?.[0] ?? state.error ?? t("internalAudit.error")}
          </span>
        )
      ) : (
        <FormAlert state={state} />
      )}
      <input type="hidden" name="$path" value={path} />
      {method && <input type="hidden" name="$method" value={method} />}
      {bools && <input type="hidden" name="$bools" value={bools.join(",")} />}
      {redirectTo && <input type="hidden" name="$redirect" value="1" />}
      {children}
      <button
        type="submit"
        className={`${primary ? "btn-primary" : "btn-secondary"} ${inline ? "h-9 text-sm" : "justify-center"}`}
        disabled={pending}
      >
        {label}
      </button>
    </ActionForm>
  );
  return dialog ? (
    <FormDialog label={label} tone={primary ? "primary" : "secondary"} done={state.ok}>
      {form}
    </FormDialog>
  ) : (
    form
  );
}

/** Add-on audit_documents — attach a supporting document (PDF, image, Office, mail, zip; 20 MB max). */
export function DocumentUpload({ auditId }: { auditId: string }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(uploadAuditDocument, {});
  return (
    <ActionForm action={action} state={state} noValidate className="flex flex-wrap items-end gap-2">
      <input type="hidden" name="audit_id" value={auditId} />
      <label className="flex min-w-56 flex-1 flex-col gap-1 text-sm">
        <span className="text-muted">{t("internalAudit.docs.file")}</span>
        <input
          type="file"
          name="file"
          required
          accept=".pdf,.png,.jpg,.jpeg,.docx,.xlsx,.csv,.txt,.msg,.eml,.zip"
          className="text-sm"
        />
      </label>
      <input
        name="title"
        aria-label={t("internalAudit.docs.title")}
        placeholder={t("internalAudit.docs.title")}
        className="input h-9 min-w-48 flex-1"
      />
      <button type="submit" className="btn-secondary h-9 text-sm" disabled={pending}>
        {t("internalAudit.docs.add")}
      </button>
      {(state.error || state.fields) && (
        <span role="alert" className="w-full text-xs text-danger">
          {Object.values(state.fields ?? {})[0]?.[0] ?? state.error}
        </span>
      )}
      {state.ok && <span className="w-full text-xs text-success">{state.ok}</span>}
    </ActionForm>
  );
}
