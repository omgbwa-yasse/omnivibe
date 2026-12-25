"use client";

import { type ReactNode, useActionState } from "react";

import { type AddonResult, addonPost } from "@/app/addon-actions";

/** A button (with optional extra fields) that posts to an add-on action and shows the result. */
export function AddonButton({
  path,
  page,
  label,
  ok,
  fields = {},
  children,
  primary = false,
  id,
}: {
  path: string;
  page: string;
  label: string;
  ok?: string;
  fields?: Record<string, string | number>;
  children?: ReactNode;
  primary?: boolean;
  /** Form id, so that inputs placed elsewhere (a table) can join it with form="…". */
  id?: string;
}) {
  const [state, action, pending] = useActionState<AddonResult, FormData>(addonPost, {});
  return (
    <form id={id} action={action} className="flex flex-wrap items-center gap-2">
      <input type="hidden" name="path" value={path} />
      <input type="hidden" name="page" value={page} />
      {ok && <input type="hidden" name="ok" value={ok} />}
      {Object.entries(fields).map(([k, v]) => (
        <input key={k} type="hidden" name={k} value={v} />
      ))}
      {children}
      <button type="submit" className={primary ? "btn-primary" : "btn-secondary"} disabled={pending}>
        {pending ? "…" : label}
      </button>
      {state.error && (
        <span role="alert" className="text-sm text-danger">
          {state.error}
        </span>
      )}
      {state.ok && (
        <span role="status" className="text-sm text-success">
          {state.ok}
        </span>
      )}
    </form>
  );
}
