"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { TagsInput } from "@/components/tags-input";
import type { FieldMeta } from "@/lib/apps";
import type { AppsText } from "@/lib/apps-text";

import { saveRecord } from "./actions";

type Options = Record<string, { value: string; label: string }[]>;

const INPUT_TYPE: Record<string, string> = {
  integer: "number",
  decimal: "text",
  date: "date",
  datetime: "datetime-local",
  time: "time",
  email: "email",
  url: "url",
};

function initial(f: FieldMeta, values: Record<string, unknown>, fixed: Record<string, string>): string {
  if (fixed[f.name] !== undefined) return fixed[f.name];
  const v = values[f.name] ?? f.default;
  if (v === null || v === undefined) return "";
  if (f.type === "json") return JSON.stringify(v);
  if (f.type === "datetime" && typeof v === "string") return v.slice(0, 16);
  return String(v);
}

/** One input per writable field of the schema; `fixed` pre-fills and hides a link (child records). */
export function FieldInput({
  f,
  values,
  options,
  fixed = {},
  state,
  text,
  entityId,
}: {
  f: FieldMeta;
  values: Record<string, unknown>;
  options: Options;
  fixed?: Record<string, string>;
  state: FormState;
  text: AppsText;
  entityId?: number;
}) {
  const value = initial(f, values, fixed);
  const err = fieldError(state, f.name);
  const hint = f.help || (f.type === "json" && !f.list ? text.jsonHint : undefined);
  if (fixed[f.name] !== undefined) return <input type="hidden" name={f.name} value={value} />;
  if (f.type === "boolean") {
    return (
      <label className="flex items-center gap-2 text-sm font-medium">
        <input type="checkbox" name={f.name} defaultChecked={value === "true"} className="size-4" />
        {f.label}
      </label>
    );
  }
  // Links to other records pile up over time: always the universal picker, read page by page from the API.
  if (f.type === "relation" && f.related) {
    const label = values[`${f.field}_label`];
    return (
      <Select
        name={f.name}
        label={f.label}
        required={f.required}
        defaultValue={value}
        placeholder={f.required && value ? undefined : "—"}
        options={options[f.name] ?? []}
        source={{ endpoint: f.related.endpoint, labelField: f.related.label_field, entity: entityId, extra: f.related.extra }}
        defaultLabel={label == null ? undefined : String(label)}
        error={err}
        hint={hint}
      />
    );
  }
  // Fixed lists (states, priorities, kinds): a native dropdown.
  if (f.type === "choice" || (f.type === "relation" && options[f.name] !== undefined)) {
    const opts = f.type === "choice" ? f.choices! : options[f.name];
    return (
      <Select
        name={f.name}
        label={f.label}
        required={f.required}
        defaultValue={value}
        placeholder={f.required && value ? undefined : "—"}
        options={opts}
        error={err}
        hint={hint}
      />
    );
  }
  if (f.type === "json" && f.list) {
    return (
      <div className="flex flex-col gap-1">
        <label htmlFor={f.name} className="text-sm font-medium">
          {f.label}
        </label>
        <TagsInput name={f.name} id={f.name} defaultValue={value} invalid={!!err} />
        {err && <p className="text-xs text-danger">{err}</p>}
        {hint && !err && <p className="text-xs text-muted">{hint}</p>}
      </div>
    );
  }
  if (f.type === "textarea" || f.type === "json") {
    return (
      <TextArea name={f.name} label={f.label} required={f.required} defaultValue={value} error={err} hint={hint} />
    );
  }
  return (
    <Field
      name={f.name}
      label={f.label}
      required={f.required}
      type={INPUT_TYPE[f.type] ?? "text"}
      inputMode={f.type === "decimal" ? "decimal" : undefined}
      step={f.type === "integer" ? 1 : undefined}
      defaultValue={value}
      error={err}
      hint={hint}
    />
  );
}

/** Create or edit form generated from the module schema. */
export function RecordForm({
  endpoint,
  base,
  fields,
  options,
  entityId,
  id,
  values = {},
  fixed = {},
  stay = false,
  text,
}: {
  endpoint: string;
  base: string;
  fields: FieldMeta[];
  options: Options;
  entityId: number;
  id?: string;
  values?: Record<string, unknown>;
  fixed?: Record<string, string>;
  stay?: boolean;
  text: AppsText;
}) {
  const [state, action, pending] = useActionState<FormState, FormData>(saveRecord, {});
  const writable = fields.filter((f) => f.writable);
  const meta = writable.map((f) => ({ name: f.name, type: f.type === "relation" ? "relation" : f.type }));
  return (
    <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={state} />
      <input type="hidden" name="__endpoint" value={endpoint} />
      <input type="hidden" name="__base" value={base} />
      <input type="hidden" name="__meta" value={JSON.stringify(meta)} />
      <input type="hidden" name="entity_id" value={entityId} />
      {id && <input type="hidden" name="__id" value={id} />}
      {stay && <input type="hidden" name="__stay" value="1" />}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {writable.map((f) =>
          fixed[f.name] !== undefined ? (
            <FieldInput
              key={f.name}
              f={f}
              values={values}
              options={options}
              fixed={fixed}
              state={state}
              text={text}
              entityId={entityId}
            />
          ) : (
            <div
              key={f.name}
              className={f.type === "textarea" || (f.type === "json" && !f.list) ? "sm:col-span-2" : undefined}
            >
              <FieldInput
                f={f}
                values={values}
                options={options}
                fixed={fixed}
                state={state}
                text={text}
                entityId={entityId}
              />
            </div>
          ),
        )}
      </div>
      <button type="submit" className="btn-primary justify-center self-end px-6" disabled={pending}>
        {id ? text.save : text.create}
      </button>
    </ActionForm>
  );
}
