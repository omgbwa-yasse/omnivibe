"use client";

import { useActionState } from "react";

import { FormDialog, useDialogForm } from "@/components/form-dialog";
import { ActionForm, FormAlert, type FormState } from "@/components/form";
import { DESTRUCTIVE } from "@/components/confirm-button";
import { useT } from "@/i18n/client";

import { submitPrivacy } from "./actions";

/** Generic form of module 125: posts its fields to `/privacy/{path}` (see actions.ts). */
export function PrivacyForm({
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
  method?: "PATCH";
  bools?: string[];
  redirectTo?: "processings" | "requests" | "breaches";
  primary?: boolean;
  inline?: boolean;
  confirm?: string;
  children?: React.ReactNode;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(submitPrivacy, {});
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
            {Object.values(state.fields ?? {})[0]?.[0] ?? state.error ?? t("privacy.error")}
          </span>
        )
      ) : (
        <FormAlert state={state} />
      )}
      <input type="hidden" name="$path" value={path} />
      {method && <input type="hidden" name="$method" value={method} />}
      {bools && <input type="hidden" name="$bools" value={bools.join(",")} />}
      {redirectTo && <input type="hidden" name="$redirect" value={redirectTo} />}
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
