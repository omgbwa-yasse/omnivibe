"use client";

import { useActionState } from "react";

import { ActionForm, FormAlert, type FormState } from "@/components/form";
import { FormDialog, useDialogForm } from "@/components/form-dialog";
import { DESTRUCTIVE } from "@/components/confirm-button";
import { useT } from "@/i18n/client";

/**
 * Small form around a Server Action `(prev, form) => FormState`: the fields are passed as children,
 * field errors returned by Django are listed under the alert.
 */
export function SubmitForm({
  action,
  label,
  children,
  className = "flex flex-wrap items-end gap-3",
  tone = "primary",
  confirm,
  inline,
}: {
  action: (prev: FormState, form: FormData) => Promise<FormState>;
  label: React.ReactNode;
  children?: React.ReactNode;
  className?: string;
  tone?: "primary" | "secondary";
  /** Confirmation question; by default asked for a destructive label (delete, cancel, revoke…). */
  confirm?: string | false;
  /** Keep the form on the page (the page is the form, e.g. an entry-entry tab). */
  inline?: boolean;
}) {
  const { t } = useT();
  const [state, run, pending] = useActionState<FormState, FormData>(action, {});
  const fields = Object.entries(state.fields ?? {}).filter(([k]) => k !== "__all__");
  const dialog = useDialogForm(!!children && !inline);
  const form = (
    <ActionForm
      action={run}
      state={state}
      className="flex flex-col gap-2"
      onSubmitCapture={(e) => {
        const text = typeof label === "string" ? label : "";
        const ask =
          confirm === false
            ? null
            : (confirm ?? (DESTRUCTIVE.test(text) ? t("common.confirmAction", { action: text }) : null));
        if (ask && !window.confirm(ask)) e.preventDefault();
      }}
    >
      <FormAlert state={state} />
      {fields.length > 0 && (
        <ul className="text-sm text-danger-text">
          {fields.map(([k, v]) => (
            <li key={k}>
              <span className="font-medium">{k}</span> : {v.join(" ")}
            </li>
          ))}
        </ul>
      )}
      <div className={className}>
        {children}
        <button
          type="submit"
          className={`btn-${tone} ${pending ? "cursor-wait opacity-60" : ""}`}
          disabled={pending}
          aria-busy={pending || undefined}
        >
          {label}
        </button>
      </div>
    </ActionForm>
  );
  return dialog ? (
    <FormDialog label={label} tone={tone} done={state.ok}>
      {form}
    </FormDialog>
  ) : (
    form
  );
}
