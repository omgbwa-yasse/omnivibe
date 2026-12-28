"use client";

import { useActionState, useEffect, useState } from "react";
import { Download } from "lucide-react";

import { ActionForm, FormAlert, type FormState } from "@/components/form";
import type { AppsText } from "@/lib/apps-text";

import { bulkAction } from "./actions";

export const BULK_FORM = "bulk-form";
const boxes = () => Array.from(document.querySelectorAll<HTMLInputElement>(`input[form="${BULK_FORM}"][name="ids"]`));

/** Header checkbox of a list: selects or clears every row of the page. */
export function SelectAll({ label }: { label: string }) {
  return (
    <input
      type="checkbox"
      aria-label={label}
      className="size-4"
      onChange={(e) => {
        for (const b of boxes()) b.checked = e.currentTarget.checked;
        document.dispatchEvent(new Event("bulk-change"));
      }}
    />
  );
}

/** Row checkbox, tied to the bulk form by its `form` attribute. */
export function SelectRow({ id, label }: { id: string | number; label: string }) {
  return (
    <input
      type="checkbox"
      name="ids"
      value={String(id)}
      form={BULK_FORM}
      aria-label={label}
      className="size-4"
      onChange={() => document.dispatchEvent(new Event("bulk-change"))}
    />
  );
}

/**  's action bar: shows once rows are selected; runs one operation on all of them or exports them. */
export function BulkBar({
  endpoint,
  page,
  actions,
  exportHref,
  inline = false,
  text,
}: {
  endpoint: string;
  page: string;
  actions: { name: string; label: string }[];
  exportHref: string;
  /** Inside the list toolbar line (no own row). */
  inline?: boolean;
  text: AppsText;
}) {
  const [state, run, pending] = useActionState<FormState, FormData>(bulkAction, {});
  const [count, setCount] = useState(0);
  const [ids, setIds] = useState<string[]>([]);
  useEffect(() => {
    const sync = () => {
      const on = boxes().filter((b) => b.checked);
      setCount(on.length);
      setIds(on.map((b) => b.value));
    };
    document.addEventListener("bulk-change", sync);
    return () => document.removeEventListener("bulk-change", sync);
  }, []);
  useEffect(() => {
    if (state.ok) {
      for (const b of boxes()) b.checked = false;
      document.dispatchEvent(new Event("bulk-change"));
    }
  }, [state]);
  const href = ids.length ? `${exportHref}${exportHref.includes("?") ? "&" : "?"}ids=${ids.join(",")}` : exportHref;
  return (
    <div className={inline ? "contents" : "flex flex-col gap-2"}>
      <ActionForm
        id={BULK_FORM}
        action={run}
        state={state}
        className="flex flex-wrap items-center gap-2"
        aria-label={text.bulkRun}
      >
        <input type="hidden" name="__endpoint" value={endpoint} />
        <input type="hidden" name="__page" value={page} />
        {count > 0 && (
          <>
            <span className="rounded-md bg-brand-subtle px-2 py-1 text-sm font-medium text-brand" role="status">
              {count} {text.selected}
            </span>
            {actions.length > 0 && (
              <>
                <label className="sr-only" htmlFor="bulk-action">
                  {text.bulkChoose}
                </label>
                <select id="bulk-action" name="__action" required className="input w-auto" defaultValue="">
                  <option value="" disabled>
                    {text.bulkChoose}
                  </option>
                  {actions.map((a) => (
                    <option key={a.name} value={a.name}>
                      {a.label}
                    </option>
                  ))}
                </select>
                <button className="btn-primary" disabled={pending}>
                  {text.bulkRun}
                </button>
              </>
            )}
          </>
        )}
        <a href={href} className="btn-secondary inline-flex items-center gap-1.5" download title={text.exportCsv}>
          <Download className="size-4" aria-hidden /> <span className="max-sm:sr-only">{text.exportCsv}</span>
          {count > 0 ? ` (${count})` : ""}
        </a>
      </ActionForm>
      {(state.error || state.ok) && (
        <div className={`whitespace-pre-line ${inline ? "basis-full" : ""}`}>
          <FormAlert state={state} />
        </div>
      )}
    </div>
  );
}
