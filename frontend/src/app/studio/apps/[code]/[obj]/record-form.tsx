"use client";

import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, FormAlert, fieldError, type FormState } from "@/components/form";
import { Picker } from "@/components/picker";
import { useT } from "@/i18n/client";
import type { StudioObject, StudioRecordRow } from "@/lib/api";

import { saveRecord } from "../../../actions";

/** Form generated from the field definitions (no code supplied by the designer). */
export function RecordForm({
  entityId,
  module,
  obj,
  record,
}: {
  entityId: number;
  module: string;
  obj: StudioObject;
  record?: StudioRecordRow;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveRecord, {});
  const fields = obj.fields.filter((f) => !f.is_archived && f.type !== "formula");
  const booleans = fields.filter((f) => f.type === "boolean").map((f) => f.code);
  const value = (code: string) => record?.data[code];
  return (
    <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="module" value={module} />
      <input type="hidden" name="object" value={obj.code} />
      <input type="hidden" name="booleans" value={booleans.join(",")} />
      {record && <input type="hidden" name="record" value={record.id} />}
      {obj.extends && !record && (
        <label className="flex flex-col text-sm sm:col-span-2" htmlFor="parent_id">
          {t("studio.parent", { target: obj.extends })}
          <input
            id="parent_id"
            name="parent_id"
            required
            className="input"
            aria-invalid={fieldError(state, "parent_id") ? true : undefined}
          />
          {fieldError(state, "parent_id") && <span className="text-danger-text">{fieldError(state, "parent_id")}</span>}
        </label>
      )}
      {fields.map((f) => {
        const id = `rf-${f.code}`;
        const err = fieldError(state, f.code);
        const common = { id, name: `f:${f.code}`, "aria-invalid": err ? true : undefined } as const;
        let input: React.ReactNode;
        if (f.type === "long_text")
          input = <textarea {...common} rows={3} defaultValue={String(value(f.code) ?? "")} className="input" />;
        else if (f.type === "boolean")
          input = <input {...common} type="checkbox" defaultChecked={value(f.code) === true} />;
        else if (f.type === "choice" || f.type === "multichoice")
          input = (
            <select
              {...common}
              multiple={f.type === "multichoice"}
              defaultValue={(value(f.code) as string | string[] | undefined) ?? (f.type === "multichoice" ? [] : "")}
              className="input"
            >
              {f.type === "choice" && <option value="">—</option>}
              {f.choices.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.label}
                </option>
              ))}
            </select>
          );
        else if (f.type === "relation" && f.target && !f.target.includes("."))
          // Records of the linked object pile up: universal picker read page by page.
          input = (
            <Picker
              id={id}
              name={`f:${f.code}`}
              options={[]}
              defaultValue={String(value(f.code) ?? "")}
              placeholder="—"
              label={f.label}
              invalid={!!err}
              source={{
                endpoint: `studio/modules/${module}/objects/${f.target}/records`,
                labelField: "_label",
                entity: entityId,
                extra: { picker: "1" },
              }}
            />
          );
        else
          input = (
            <input
              {...common}
              type={
                f.type === "date" ? "date" : f.type === "email" ? "email" : f.type === "integer" ? "number" : "text"
              }
              inputMode={f.type === "decimal" || f.type === "money" ? "decimal" : undefined}
              defaultValue={String(value(f.code) ?? "")}
              placeholder={f.type === "relation" ? t("studio.relationHint", { target: f.target }) : undefined}
              className="input"
            />
          );
        return (
          <label
            key={f.code}
            htmlFor={id}
            className={`flex text-sm ${f.type === "boolean" ? "items-center gap-2" : "flex-col"} ${f.type === "long_text" ? "sm:col-span-2" : ""}`}
          >
            <span>
              {f.label}
              {f.required && <span className="text-danger-text"> *</span>}
            </span>
            {input}
            {err && <span className="text-danger-text">{err}</span>}
          </label>
        );
      })}
      <div>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
