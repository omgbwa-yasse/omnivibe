"use client";

import { useActionState, useRef } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { DESTRUCTIVE } from "@/components/confirm-button";
import { useT } from "@/i18n/client";

import { matterStep, openMatter, requestAdvice, saveReference, updateMatter } from "./actions";

type Opt = { value: string | number; label: string };

function useForm(fn: (s: FormState, f: FormData) => Promise<FormState>) {
  const [state, action, pending] = useActionState<FormState, FormData>(fn, {});
  return { state, action, pending, err: (f: string) => fieldError(state, f) };
}

function Hidden({ values }: { values: Record<string, string | number> }) {
  return (
    <>
      {Object.entries(values).map(([k, v]) => (
        <input key={k} type="hidden" name={k} value={v} />
      ))}
    </>
  );
}

function browserOffset(): string {
  const m = -new Date().getTimezoneOffset();
  const abs = Math.abs(m);
  return `${m >= 0 ? "+" : "-"}${String(Math.floor(abs / 60)).padStart(2, "0")}:${String(abs % 60).padStart(2, "0")}`;
}

const RISKS = ["remote", "possible", "probable"] as const;
const ROLES = ["plaintiff", "defendant", "other"] as const;

/** B01 — a lawyer opens a matter. */
export function OpenForm({ entityId, types, jurisdictions }: { entityId: number; types: Opt[]; jurisdictions: Opt[] }) {
  const { t } = useT();
  const f = useForm(openMatter);
  const form = (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <Select
        name="type_id"
        required
        label={t("legal.form.type")}
        placeholder="—"
        options={types}
        error={f.err("type_id")}
      />
      <Field name="title" required label={t("legal.form.title")} error={f.err("title")} />
      <TextArea name="description" label={t("legal.form.description")} />
      <Select name="jurisdiction_id" label={t("legal.form.jurisdiction")} placeholder="—" options={jurisdictions} />
      <Field name="court_reference" label={t("legal.form.courtReference")} />
      <Select
        name="our_role"
        label={t("legal.form.ourRole")}
        defaultValue="other"
        options={ROLES.map((r) => ({ value: r, label: t(`legal.role.${r}`) }))}
      />
      <div className="grid grid-cols-2 gap-2">
        <Field
          name="claimed_amount"
          type="number"
          min="0"
          step="any"
          label={t("legal.form.claimed")}
          error={f.err("claimed_amount")}
        />
        <Select
          name="risk"
          label={t("legal.form.risk")}
          defaultValue="possible"
          options={RISKS.map((r) => ({ value: r, label: t(`legal.risk.${r}`) }))}
        />
      </div>
      <Field
        name="provision_amount"
        type="number"
        min="0"
        step="any"
        label={t("legal.form.provision")}
        hint={t("legal.form.provisionHint")}
        error={f.err("provision_amount")}
      />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="confidential" /> {t("legal.form.confidential")}
      </label>
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("legal.open")}
      </button>
    </ActionForm>
  );
  return form;
}

/** A01 — any employee asks the legal team. */
export function AdviceForm({ entityId }: { entityId: number }) {
  const { t } = useT();
  const f = useForm(requestAdvice);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <Field name="title" required label={t("legal.form.subject")} error={f.err("title")} />
      <TextArea name="question" required label={t("legal.form.question")} error={f.err("question")} />
      <Field name="wanted_by" type="date" label={t("legal.form.wantedBy")} error={f.err("wanted_by")} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="confidential" /> {t("legal.form.confidential")}
      </label>
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("legal.ask")}
      </button>
    </ActionForm>
  );
}

/** F08 — risk and amounts (and the advice text for an advice matter). */
export function RiskForm({
  id,
  advice,
  values,
  jurisdictions,
}: {
  id: string;
  advice: boolean;
  values: {
    risk: string;
    claimed: string;
    provision: string;
    reference: string;
    role: string;
    jurisdiction: string;
    adviceText: string;
  };
  jurisdictions: Opt[];
}) {
  const { t } = useT();
  const f = useForm(updateMatter);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ id }} />
      {advice ? (
        <TextArea name="advice" label={t("legal.form.advice")} defaultValue={values.adviceText} rows={8} />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2">
            <Select
              name="risk"
              label={t("legal.form.risk")}
              defaultValue={values.risk}
              options={RISKS.map((r) => ({ value: r, label: t(`legal.risk.${r}`) }))}
            />
            <Select
              name="our_role"
              label={t("legal.form.ourRole")}
              defaultValue={values.role}
              options={ROLES.map((r) => ({ value: r, label: t(`legal.role.${r}`) }))}
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <Field
              name="claimed_amount"
              type="number"
              min="0"
              step="any"
              label={t("legal.form.claimed")}
              defaultValue={values.claimed}
            />
            <Field
              name="provision_amount"
              type="number"
              min="0"
              step="any"
              label={t("legal.form.provision")}
              defaultValue={values.provision}
              error={f.err("provision_amount")}
            />
          </div>
          <Select
            name="jurisdiction_id"
            label={t("legal.form.jurisdiction")}
            placeholder="—"
            options={jurisdictions}
            defaultValue={values.jurisdiction}
          />
          <Field name="court_reference" label={t("legal.form.courtReference")} defaultValue={values.reference} />
        </>
      )}
      <button type="submit" className="btn-secondary justify-center" disabled={f.pending}>
        {t("legal.save")}
      </button>
    </ActionForm>
  );
}

/** Generic step form: a few fields posted to `/legal/matters/{id}/{step}`. */
export function StepForm({
  id,
  step,
  label,
  primary,
  datetime,
  children,
}: {
  id: string;
  step: string;
  label: string;
  primary?: boolean;
  datetime?: boolean;
  children?: React.ReactNode;
}) {
  const f = useForm(matterStep);
  const tz = useRef<HTMLInputElement>(null);
  return (
    <ActionForm
      action={f.action}
      state={f.state}
      className="flex flex-col gap-3"
      noValidate
      onSubmitCapture={(e) => {
        if (DESTRUCTIVE.test(label) && !window.confirm(`${label} ?`)) {
          e.preventDefault();
          return;
        }
        if (tz.current) tz.current.value = browserOffset();
      }}
    >
      <FormAlert state={f.state} />
      <Hidden values={{ id, step }} />
      {datetime && <input ref={tz} type="hidden" name="tz" defaultValue="" />}
      {children}
      <button
        type="submit"
        className={`${primary ? "btn-primary" : "btn-secondary"} justify-center`}
        disabled={f.pending}
      >
        {label}
      </button>
    </ActionForm>
  );
}

/** Small inline button for a sub-object step (deadline done, cost paid…). */
export function InlineStep({ id, step, label, reason }: { id: string; step: string; label: string; reason?: string }) {
  const { t } = useT();
  const f = useForm(matterStep);
  return (
    <ActionForm action={f.action} state={f.state} className="flex items-center gap-2">
      <Hidden values={{ id, step }} />
      {reason !== undefined && (
        <input name="reason" required aria-label={reason} placeholder={reason} className="input h-8 w-40 text-sm" />
      )}
      <button type="submit" className="btn-secondary h-8 text-xs" disabled={f.pending}>
        {label}
      </button>
      {(f.state.error || f.state.fields) && (
        <span role="alert" className="text-xs text-danger">
          {Object.values(f.state.fields ?? {})[0]?.[0] ?? f.state.error ?? t("legal.error")}
        </span>
      )}
    </ActionForm>
  );
}

/** F01 / F06 — one reference row (type, jurisdiction or deadline rule): create, or update by code. */
export function ReferenceForm({
  entityId,
  kind,
  initial,
  children,
}: {
  entityId: number;
  kind: "types" | "jurisdictions" | "rules";
  initial?: { code: string; labels: Record<string, string>; is_active: boolean };
  children?: React.ReactNode;
}) {
  const { t } = useT();
  const f = useForm(saveReference);
  const p = `${kind}-${initial?.code ?? "new"}`;
  return (
    <ActionForm action={f.action} state={f.state} className="grid gap-3 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={f.state} />
      </div>
      <Hidden values={{ entity_id: entityId, ref: kind }} />
      {initial ? (
        <input type="hidden" name="code" value={initial.code} />
      ) : (
        <Field id={`${p}-code`} name="code" required label={t("legal.settings.code")} error={f.err("code")} />
      )}
      <Field
        id={`${p}-fr`}
        name="label_fr"
        required
        label={t("legal.settings.labelFr")}
        defaultValue={initial?.labels.fr ?? ""}
        error={f.err("labels")}
      />
      <Field
        id={`${p}-en`}
        name="label_en"
        label={t("legal.settings.labelEn")}
        defaultValue={initial?.labels.en ?? ""}
      />
      {children}
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="is_active" defaultChecked={initial?.is_active ?? true} />{" "}
        {t("legal.settings.active")}
      </label>
      <button type="submit" className="btn-secondary justify-center sm:col-span-2" disabled={f.pending}>
        {t(initial ? "legal.settings.save" : "legal.settings.add")}
      </button>
    </ActionForm>
  );
}
