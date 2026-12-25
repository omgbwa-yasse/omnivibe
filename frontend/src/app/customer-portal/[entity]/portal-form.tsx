"use client";

import { useActionState, useState } from "react";

import { submitPortalForm, type FormAnswer, type PortalFormSpec } from "./actions";

/** A form declared by an add-on (report an incident, declare a claim…), folded until asked for. */
export function PortalFormBlock({ entity, form }: { entity: number; form: PortalFormSpec }) {
  const [open, setOpen] = useState(false);
  const [state, action, pending] = useActionState<FormAnswer, FormData>(submitPortalForm, {});
  if (!open) {
    return (
      <button type="button" className="btn-secondary mt-3 w-fit" onClick={() => setOpen(true)}>
        {form.title}
      </button>
    );
  }
  return (
    <form action={action} className="mt-3 flex flex-col gap-3 rounded border border-line p-3">
      <h3 className="font-medium">{form.title}</h3>
      <input type="hidden" name="entity" value={entity} />
      <input type="hidden" name="form_id" value={form.id} />
      {state.error && (
        <p role="alert" className="rounded bg-red-50 p-2 text-sm text-red-800">
          {state.error}
        </p>
      )}
      {state.ok && (
        <p role="status" className="rounded bg-green-50 p-2 text-sm text-green-900">
          {state.ok}
        </p>
      )}
      {form.fields.map((f) => {
        const id = `${form.id}-${f.name}`;
        return (
          <label key={f.name} htmlFor={id} className="flex flex-col gap-1 text-sm">
            <span className="font-medium">
              {f.label}
              {f.required && <span aria-hidden> *</span>}
            </span>
            {f.type === "textarea" ? (
              <textarea id={id} name={f.name} rows={3} required={f.required} className="input" />
            ) : f.type === "select" ? (
              <select
                id={id}
                name={f.name}
                required={f.required}
                className="input"
                defaultValue={f.options.length === 1 ? String(f.options[0].value) : ""}
              >
                {f.options.length !== 1 && <option value="">—</option>}
                {f.options.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            ) : (
              <input
                id={id}
                name={f.name}
                type={f.type === "date" ? "date" : "text"}
                required={f.required}
                className="input"
              />
            )}
          </label>
        );
      })}
      <div className="flex gap-2">
        <button type="submit" className="btn-primary" disabled={pending}>
          Envoyer
        </button>
        <button type="button" className="btn-secondary" onClick={() => setOpen(false)}>
          Fermer
        </button>
      </div>
    </form>
  );
}
