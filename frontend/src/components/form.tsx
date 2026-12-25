"use client";

import { startTransition, useEffect, useRef } from "react";
import { CircleAlert } from "lucide-react";
import { Picker, type PickerSource } from "@/components/picker";

/** Server Action state shared by every form. Django field errors are keyed by field name. */
/** `candidates`: possible duplicates returned by a create (contacts A02). */
export type FormState = {
  error?: string;
  fields?: Record<string, string[]>;
  ok?: string;
  candidates?: { id: string; name: string; detail: string }[];
};

/** Django reports FK errors on `correspondent`, the form posts `correspondent_id`. */
export function fieldError(state: FormState, name: string): string | undefined {
  const f = state.fields;
  if (!f) return undefined;
  return (f[name] ?? f[name.replace(/_id$/, "")])?.join(" ");
}

/**
 * <form> for a useActionState action that keeps what the user typed when the server refuses it.
 *
 * React 19 resets a form after every action submission, even a failed one, so a validation error
 * would wipe every field. Here the action runs from onSubmit (no automatic reset); the fields are
 * reset only once the action succeeds (`state.ok`). Without JavaScript, `action` still posts.
 */
export function ActionForm({
  action,
  state,
  children,
  ...rest
}: { action: (data: FormData) => void; state?: FormState; children: React.ReactNode } & Omit<
  React.FormHTMLAttributes<HTMLFormElement>,
  "action" | "onSubmit"
>) {
  const ref = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (state?.ok) ref.current?.reset();
  }, [state]);
  return (
    <form
      {...rest}
      ref={ref}
      action={action}
      onSubmit={(event) => {
        event.preventDefault();
        const submitter = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
        const data = new FormData(event.currentTarget, submitter);
        startTransition(() => action(data));
      }}
    >
      {children}
    </form>
  );
}

export function FormAlert({ state }: { state: FormState }) {
  if (state.ok) {
    return (
      <p
        role="status"
        className="rounded-md bg-success-subtle p-3 text-success-text dark:bg-success/20 dark:text-green-200"
      >
        {state.ok}
      </p>
    );
  }
  if (!state.error) return null;
  const general = state.fields?.__all__?.join(" ");
  return (
    <div
      role="alert"
      className="flex items-center gap-2 rounded-md bg-danger-subtle p-3 text-danger-text dark:bg-danger/20 dark:text-red-200"
    >
      <CircleAlert className="size-4 shrink-0" aria-hidden /> {general ?? state.error}
    </div>
  );
}

/** `id` defaults to `name`; pass it when the same form appears several times on a page. */
type Common = {
  name: string;
  id?: string;
  label: string;
  error?: string;
  required?: boolean;
  hint?: string;
  className?: string;
};

function Wrap({
  id,
  label,
  error,
  required,
  hint,
  className,
  children,
}: Omit<Common, "name"> & { id: string; children: React.ReactNode }) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {label}{" "}
        {required && (
          <span className="text-danger-text" aria-hidden>
            *
          </span>
        )}
      </label>
      {children}
      {error ? (
        <p id={`${id}-error`} className="mt-1 text-sm text-danger-text">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="mt-1 text-sm text-muted">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

function aria(id: string, error?: string, hint?: string) {
  return {
    "aria-invalid": !!error,
    "aria-describedby": error ? `${id}-error` : hint ? `${id}-hint` : undefined,
  };
}

const stateClass = (required?: boolean, error?: string) =>
  `${required ? "border-brand" : ""} ${error ? "border-danger bg-danger-subtle" : ""}`;

export function Field({
  name,
  id,
  label,
  error,
  required,
  hint,
  className,
  ...rest
}: Common & Omit<React.InputHTMLAttributes<HTMLInputElement>, "name" | "id">) {
  const fieldId = id ?? name;
  return (
    <Wrap {...{ id: fieldId, label, error, required, hint, className }}>
      <input
        {...rest}
        id={fieldId}
        name={name}
        required={required}
        {...aria(fieldId, error, hint)}
        className={`input ${stateClass(required, error)}`}
      />
    </Wrap>
  );
}

/**
 * From this many options a Select becomes the universal picker. Lists of records that pile up over time
 * (customers, contacts, products, employees, documents…) pass `picker` to use it whatever their current size;
 * fixed lists (states, priorities, kinds, a few settings) stay a native dropdown.
 */
export const PICKER_FROM = 10;

export function Select({
  name,
  id,
  label,
  error,
  required,
  hint,
  className,
  options,
  placeholder,
  picker,
  source,
  defaultLabel,
  ...rest
}: Common & {
  options: { value: string | number; label: string }[];
  placeholder?: string;
  /** Always open the universal picker (records that accumulate). */
  picker?: boolean;
  /** Read the picker rows from the API (search, A–Z and pages on the server). */
  source?: PickerSource;
  defaultLabel?: string;
} & Omit<React.SelectHTMLAttributes<HTMLSelectElement>, "name" | "id">) {
  const fieldId = id ?? name;
  // Long or growing lists open the universal picker (search, A–Z, pages); controlled or multiple selects stay native.
  if (
    (picker || source || options.length > PICKER_FROM) &&
    !rest.onChange &&
    rest.value === undefined &&
    !rest.multiple
  ) {
    return (
      <Wrap {...{ id: fieldId, label, error, required, hint, className }}>
        <Picker
          id={fieldId}
          name={name}
          options={options}
          defaultValue={rest.defaultValue as string | number | undefined}
          placeholder={placeholder}
          label={label}
          invalid={!!error}
          source={source}
          defaultLabel={defaultLabel}
        />
      </Wrap>
    );
  }
  return (
    <Wrap {...{ id: fieldId, label, error, required, hint, className }}>
      <select
        {...rest}
        id={fieldId}
        name={name}
        required={required}
        {...aria(fieldId, error, hint)}
        className={`input ${stateClass(required, error)}`}
      >
        {placeholder !== undefined && <option value="">{placeholder}</option>}
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </Wrap>
  );
}

export function TextArea({
  name,
  id,
  label,
  error,
  required,
  hint,
  className,
  ...rest
}: Common & Omit<React.TextareaHTMLAttributes<HTMLTextAreaElement>, "name" | "id">) {
  const fieldId = id ?? name;
  return (
    <Wrap {...{ id: fieldId, label, error, required, hint, className }}>
      <textarea
        rows={4}
        {...rest}
        id={fieldId}
        name={name}
        required={required}
        {...aria(fieldId, error, hint)}
        className={`input h-auto py-1.5 ${stateClass(required, error)}`}
      />
    </Wrap>
  );
}
