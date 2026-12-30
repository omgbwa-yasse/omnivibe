"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, type FormState } from "@/components/form";
import { DESTRUCTIVE } from "@/components/confirm-button";
import type { ActionMeta } from "@/lib/apps";
import type { AppsText } from "@/lib/apps-text";

import { runAction } from "./actions";

const INPUT_TYPE: Record<string, string> = { integer: "number", date: "date", datetime: "datetime-local" };

/** One business operation (POST …/<id>/<action>) with its parameters read from the service signature. */
export function OperationForm({
  endpoint,
  id,
  page,
  action,
  label,
  paramLabels,
  paramOptions = {},
  text,
}: {
  endpoint: string;
  id: string;
  page: string;
  action: ActionMeta;
  label: string;
  paramLabels: Record<string, string>;
  /** Records to choose from, for a parameter that is the id of one (e.g. section_id). */
  paramOptions?: Record<string, { value: string; label: string }[]>;
  text: AppsText;
}) {
  const [state, run, pending] = useActionState<FormState, FormData>(runAction, {});
  const meta = action.params.map((p) => ({ name: p.name, type: p.type }));
  const simple = action.params.length === 0 && !action.free;
  return (
    <ActionForm
      action={run}
      state={state}
      className={simple ? "contents" : "flex flex-col gap-2"}
      onSubmitCapture={(e) => {
        if (DESTRUCTIVE.test(label) && !window.confirm(`${label} ?`)) e.preventDefault();
      }}
    >
      <input type="hidden" name="__endpoint" value={endpoint} />
      <input type="hidden" name="__id" value={id} />
      <input type="hidden" name="__page" value={page} />
      <input type="hidden" name="__action" value={action.name} />
      <input type="hidden" name="__meta" value={JSON.stringify(meta)} />
      {action.params.map((p) =>
        paramOptions[p.name] ? (
          <Select
            key={p.name}
            name={p.name}
            label={paramLabels[p.name]}
            required={p.required}
            placeholder="—"
            options={paramOptions[p.name]}
          />
        ) : p.type === "boolean" ? (
          <label key={p.name} className="flex items-center gap-2 text-sm">
            <input type="checkbox" name={p.name} defaultChecked={p.default === true} className="size-4" />
            {paramLabels[p.name]}
          </label>
        ) : p.type === "json" ? (
          <TextArea
            key={p.name}
            name={p.name}
            label={paramLabels[p.name]}
            required={p.required}
            rows={2}
            defaultValue={p.default === null || p.default === undefined ? "" : JSON.stringify(p.default)}
            hint={text.jsonHint}
          />
        ) : (
          <Field
            key={p.name}
            name={p.name}
            label={paramLabels[p.name]}
            required={p.required}
            type={INPUT_TYPE[p.type] ?? "text"}
            defaultValue={p.default === null || p.default === undefined ? "" : String(p.default)}
          />
        ),
      )}
      {action.free && <TextArea name="__free" label={text.params} rows={2} hint={text.jsonHint} />}
      <button
        type="submit"
        className={`${simple ? "btn-secondary" : "btn-primary justify-center"} ${DESTRUCTIVE.test(label) ? "text-danger" : ""}`}
        disabled={pending}
      >
        {label}
      </button>
      {(state.error || !simple) && <FormAlert state={state} />}
    </ActionForm>
  );
}
