"use client";

import { useActionState, useState } from "react";
import { Archive, Package, Plus, Send } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { StudioModuleRow, StudioObject } from "@/lib/api";

import { packageAction, packageModule, saveField, saveObject, saveRule } from "../actions";

const TYPES = [
  "text",
  "long_text",
  "integer",
  "decimal",
  "money",
  "date",
  "boolean",
  "choice",
  "multichoice",
  "relation",
  "formula",
  "email",
  "phone",
];

export function ObjectForm({
  entityId,
  module,
  natives,
}: {
  entityId: number;
  module: string;
  natives: { path: string; label: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveObject, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2 text-sm" noValidate>
      <div className="basis-full">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="module" value={module} />
      <Field name="name" id="o-name" label={t("studio.objectName")} required error={err("name")} />
      <Field name="code" id="o-code" label={t("studio.code")} required error={err("code")} className="w-36" />
      <Field name="number_prefix" id="o-prefix" label={t("studio.prefix")} className="w-24" />
      <Select
        id="o-ext"
        name="extends"
        label={t("studio.extends")}
        options={[{ value: "", label: "—" }, ...natives.map((n) => ({ value: n.path, label: n.label }))]}
      />
      <button type="submit" className="btn-primary" disabled={pending}>
        <Plus className="size-4" aria-hidden /> {t("studio.addObject")}
      </button>
    </ActionForm>
  );
}

export function FieldForm({
  entityId,
  module,
  obj,
  natives,
}: {
  entityId: number;
  module: StudioModuleRow;
  obj: StudioObject;
  natives: { path: string; label: string }[];
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveField, {});
  const [type, setType] = useState("text");
  const err = (f: string) => fieldError(state, f);
  return (
    <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2 text-sm" noValidate>
      <div className="basis-full">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="module" value={module.code} />
      <input type="hidden" name="object" value={obj.code} />
      <Field name="label" id={`f-l-${obj.code}`} label={t("studio.fieldLabel")} required error={err("label")} />
      <Field
        name="code"
        id={`f-c-${obj.code}`}
        label={t("studio.code")}
        required
        error={err("code")}
        className="w-32"
      />
      <Select
        id={`f-t-${obj.code}`}
        name="type"
        label={t("studio.type")}
        value={type}
        onChange={(e) => setType(e.target.value)}
        options={TYPES.map((v) => ({ value: v, label: t(`studio.types.${v}`) }))}
      />
      {(type === "choice" || type === "multichoice") && (
        <label className="flex flex-col" htmlFor={`f-ch-${obj.code}`}>
          {t("studio.choices")}
          <textarea
            id={`f-ch-${obj.code}`}
            name="choices"
            rows={3}
            className="input w-48"
            placeholder={t("studio.onePerLine")}
          />
          {err("choices") && <span className="text-danger-text">{err("choices")}</span>}
        </label>
      )}
      {type === "relation" && (
        <Select
          id={`f-tg-${obj.code}`}
          name="target"
          label={t("studio.target")}
          options={[
            ...(module.objects ?? []).map((o) => ({ value: o.code, label: o.name })),
            ...natives.map((n) => ({ value: n.path, label: `${n.label} (${t("studio.readOnly")})` })),
          ]}
        />
      )}
      {type === "formula" && (
        <Field
          name="formula"
          id={`f-fx-${obj.code}`}
          label={t("studio.formula")}
          hint={t("studio.formulaHint")}
          error={err("formula")}
          className="w-64"
        />
      )}
      <label className="flex items-center gap-1 pb-2">
        <input type="checkbox" name="required" /> {t("studio.required")}
      </label>
      <label className="flex items-center gap-1 pb-2">
        <input type="checkbox" name="searchable" /> {t("studio.searchable")}
      </label>
      <label className="flex items-center gap-1 pb-2">
        <input type="checkbox" name="is_personal" /> {t("studio.personal")}
      </label>
      <button type="submit" className="btn-secondary" disabled={pending}>
        <Plus className="size-4" aria-hidden /> {t("studio.addField")}
      </button>
    </ActionForm>
  );
}

export function ArchiveFieldButton({
  entityId,
  module,
  obj,
  fieldId,
}: {
  entityId: number;
  module: string;
  obj: string;
  fieldId: number;
}) {
  const { t } = useT();
  const [, action, pending] = useActionState<FormState, FormData>(saveField, {});
  return (
    <form action={action}>
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="module" value={module} />
      <input type="hidden" name="object" value={obj} />
      <input type="hidden" name="id" value={fieldId} />
      <input type="hidden" name="archive" value="1" />
      <button
        type="submit"
        className="inline-flex size-8 items-center justify-center rounded text-muted hover:bg-black/5 hover:text-fg"
        disabled={pending}
        aria-label={t("studio.archiveField")}
        title={t("studio.archiveField")}
        onClick={(e) => {
          if (!window.confirm(t("studio.archiveFieldConfirm"))) e.preventDefault();
        }}
      >
        <Archive className="size-4" aria-hidden />
      </button>
    </form>
  );
}

export function RuleForm({ entityId, module, obj }: { entityId: number; module: string; obj: StudioObject }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveRule, {});
  const [kind, setKind] = useState("notify");
  return (
    <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2 text-sm" noValidate>
      <div className="basis-full">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      <input type="hidden" name="module" value={module} />
      <input type="hidden" name="object" value={obj.code} />
      <Field name="name" id={`r-n-${obj.code}`} label={t("studio.ruleName")} className="w-40" />
      <Select
        id={`r-t-${obj.code}`}
        name="trigger"
        label={t("studio.when")}
        options={["save", "create", "update"].map((v) => ({ value: v, label: t(`studio.triggers.${v}`) }))}
      />
      <Field
        name="condition"
        id={`r-c-${obj.code}`}
        label={t("studio.condition")}
        hint={t("studio.conditionHint")}
        className="w-56"
      />
      <Select
        id={`r-a-${obj.code}`}
        name="action_type"
        label={t("studio.then")}
        value={kind}
        onChange={(e) => setKind(e.target.value)}
        options={["notify", "reject", "set_field"].map((v) => ({ value: v, label: t(`studio.actions.${v}`) }))}
      />
      {kind === "set_field" ? (
        <>
          <Select
            id={`r-f-${obj.code}`}
            name="field"
            label={t("studio.field")}
            options={obj.fields.map((f) => ({ value: f.code, label: f.label }))}
          />
          <Field name="expression" id={`r-e-${obj.code}`} label={t("studio.expression")} className="w-48" />
        </>
      ) : (
        <Field name="message" id={`r-m-${obj.code}`} label={t("studio.message")} className="w-56" />
      )}
      <button type="submit" className="btn-secondary" disabled={pending}>
        <Plus className="size-4" aria-hidden /> {t("studio.addRule")}
      </button>
    </ActionForm>
  );
}

export function PackageForm({ entityId, module }: { entityId: number; module: StudioModuleRow }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(packageModule, {});
  const [pstate, submit, submitting] = useActionState<FormState, FormData>(packageAction, {});
  const err = (f: string) => fieldError(state, f);
  return (
    <div className="flex flex-col gap-3">
      <ActionForm action={action} state={state} className="flex flex-wrap items-end gap-2 text-sm" noValidate>
        <div className="basis-full">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="entity_id" value={entityId} />
        <input type="hidden" name="module" value={module.code} />
        <Field
          name="version"
          id="p-v"
          label={t("studio.version")}
          placeholder="1.0.0"
          required
          error={err("version")}
          className="w-28"
        />
        <Select
          id="p-l"
          name="license"
          label={t("studio.license")}
          options={[
            "LGPL-3.0-or-later",
            "MIT",
            "Apache-2.0",
            "CC-BY-4.0",
            "GPL-3.0-or-later",
            "LicenseRef-Proprietary",
          ].map((l) => ({ value: l, label: l }))}
        />
        <Field name="notes" id="p-n" label={t("studio.notes")} className="w-64" />
        <button type="submit" className="btn-primary" disabled={pending}>
          <Package className="size-4" aria-hidden /> {t("studio.package")}
        </button>
      </ActionForm>
      <ul className="divide-y divide-line text-sm">
        {(module.packages ?? []).map((p) => (
          <li key={p.id} className="flex flex-wrap items-center gap-3 py-2">
            <span className="font-medium">v{p.version}</span>
            <span>{p.license}</span>
            <span className="text-muted">{t(`studio.packageStatus.${p.status}`)}</span>
            {p.review_comment && <span className="text-muted">« {p.review_comment} »</span>}
            <a href={`/studio/packages/${p.id}`} className="text-brand hover:underline">
              .omnipkg.json
            </a>
            {(p.status === "draft" || p.status === "rejected") && (
              <form action={submit}>
                <input type="hidden" name="package" value={p.id} />
                <input type="hidden" name="action" value="submit" />
                <button type="submit" className="btn-secondary h-8" disabled={submitting}>
                  <Send className="size-4" aria-hidden /> {t("studio.submit")}
                </button>
              </form>
            )}
          </li>
        ))}
      </ul>
      {pstate.error && <FormAlert state={pstate} />}
    </div>
  );
}
