"use client";

import { useActionState } from "react";

import type { FormState } from "@/components/form";

/** On/off switch of one add-on of a record (association, site), saved at once. */
export function AddonSwitch({
  action,
  record,
  slug = "",
  addon,
  label,
  enabled,
  disabled,
}: {
  action: (prev: FormState, form: FormData) => Promise<FormState>;
  record: number;
  slug?: string;
  addon: string;
  label: string;
  enabled: boolean;
  disabled: boolean;
}) {
  const [state, run, pending] = useActionState<FormState, FormData>(action, {});
  return (
    <form action={run} className="flex shrink-0 flex-col items-end gap-1">
      <input type="hidden" name="record" value={record} />
      <input type="hidden" name="slug" value={slug} />
      <input type="hidden" name="addon" value={addon} />
      <input type="hidden" name="enabled" value={String(!enabled)} />
      <button
        type="submit"
        role="switch"
        aria-checked={enabled}
        aria-label={label}
        disabled={disabled || pending}
        className="flex min-h-10 items-center px-1 disabled:cursor-not-allowed disabled:opacity-50"
      >
        <span className={`flex h-6 w-11 items-center rounded-full p-0.5 ${enabled ? "bg-brand" : "bg-gray-400"}`}>
          <span
            className={`size-5 rounded-full bg-white transition-transform motion-reduce:transition-none ${
              enabled ? "translate-x-5 rtl:-translate-x-5" : ""
            }`}
          />
        </span>
      </button>
      {state.error && (
        <p role="alert" className="max-w-56 text-end text-xs text-danger">
          {state.error}
        </p>
      )}
    </form>
  );
}
