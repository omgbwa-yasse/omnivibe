"use client";

import { useActionState } from "react";

import type { FormState } from "@/components/form";

import { Problem } from "../op-form";
import { accountOp } from "./actions";

/** Connect (goes to the network), try with a demonstration page, or disconnect. */
export function AccountButton({
  op,
  value = "",
  label,
  name,
  confirm,
  primary = false,
}: {
  op: "start" | "demo" | "disconnect";
  value?: string;
  label: string;
  name?: string;
  confirm?: string;
  primary?: boolean;
}) {
  const [state, run, pending] = useActionState<FormState, FormData>(accountOp, {});
  return (
    <form
      action={run}
      className="flex flex-col items-end gap-1"
      aria-busy={pending}
      onSubmit={(e) => {
        if (confirm && !window.confirm(confirm)) e.preventDefault();
      }}
    >
      <input type="hidden" name="op" value={op} />
      <input type="hidden" name="value" value={value} />
      <button
        type="submit"
        className={primary ? "btn-primary" : "btn-secondary"}
        disabled={pending}
        aria-label={name ? `${label} : ${name}` : undefined}
      >
        {label}
      </button>
      <Problem state={state} />
    </form>
  );
}
