"use client";

import { useActionState, useState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";

import {
  actionStep,
  analyseNc,
  createAction,
  createObjective,
  createProcess,
  createReview,
  declareNc,
  ncTransition,
  recordMeasurement,
  reviewStep,
} from "./actions";

type Opt = { value: string | number; label: string };
const SECTION = "flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0";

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

/** A01 — any employee; the customer is asked for a complaint. */
export function DeclareForm({
  entityId,
  categories,
  processes,
}: {
  entityId: number;
  categories: Opt[];
  processes: Opt[];
}) {
  const { t } = useT();
  const f = useForm(declareNc);
  const [source, setSource] = useState("internal");
  const form = (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <Select
        name="source"
        label={t("quality.form.source")}
        value={source}
        onChange={(e) => setSource(e.target.value)}
        options={(["internal", "customer", "supplier", "audit", "other"] as const).map((s) => ({
          value: s,
          label: t(`quality.source.${s}`),
        }))}
      />
      {source === "customer" && (
        <Field name="customer" required label={t("quality.form.customer")} error={f.err("customer")} />
      )}
      <Field name="title" required label={t("quality.form.title")} error={f.err("title")} />
      <TextArea name="description" label={t("quality.form.description")} />
      <Select
        name="category_id"
        label={t("quality.form.category")}
        placeholder="—"
        options={categories}
        error={f.err("category_id")}
      />
      <Select
        name="process_id"
        label={t("quality.form.process")}
        placeholder="—"
        options={processes}
        error={f.err("process_id")}
      />
      <Select
        name="severity"
        label={t("quality.form.severity")}
        placeholder={t("quality.form.severityDefault")}
        options={(["minor", "major", "critical"] as const).map((s) => ({
          value: s,
          label: t(`quality.severity.${s}`),
        }))}
      />
      <TextArea
        name="correction"
        rows={2}
        label={t("quality.form.correction")}
        hint={t("quality.form.correctionHint")}
      />
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("quality.actions.declare")}
      </button>
    </ActionForm>
  );
  return form;
}

type NcLike = {
  id: string;
  source: string;
  correction: string;
  disposition: string;
  analysis_method: string;
  causes_5m: string[];
  root_cause: string;
  customer_response: string;
  allowed_actions: string[];
};

/** A02–A04, A08, A09 — panel of the NC sheet. */
export function NcPanel({ nc, members }: { nc: NcLike; members: Opt[] }) {
  const { t } = useT();
  const analysis = useForm(analyseNc);
  const step = useForm(ncTransition);
  const plan = useForm(createAction);
  const can = (a: string) => nc.allowed_actions.includes(a);
  if (nc.allowed_actions.length === 0) return <p className="text-sm text-muted">{t("quality.noAction")}</p>;
  return (
    <div className="flex flex-col gap-4">
      {can("start_analysis") && (
        <ActionForm action={step.action} state={step.state} className={SECTION} noValidate>
          <FormAlert state={step.state} />
          <Hidden values={{ id: nc.id, action: "start-analysis" }} />
          <button type="submit" className="btn-primary justify-center" disabled={step.pending}>
            {t("quality.actions.startAnalysis")}
          </button>
        </ActionForm>
      )}
      {can("analyse") && (
        <ActionForm action={analysis.action} state={analysis.state} className={SECTION} noValidate>
          <h2 className="font-medium">{t("quality.analysis")}</h2>
          <FormAlert state={analysis.state} />
          <Hidden values={{ id: nc.id }} />
          <TextArea name="correction" rows={2} defaultValue={nc.correction} label={t("quality.form.correction")} />
          <Select
            name="disposition"
            label={t("quality.form.disposition")}
            defaultValue={nc.disposition}
            options={(["", "rework", "concession", "scrap", "return"] as const).map((d) => ({
              value: d,
              label: t(`quality.disposition.${d || "none"}`),
            }))}
          />
          <Select
            name="analysis_method"
            label={t("quality.form.method")}
            defaultValue={nc.analysis_method}
            options={(["", "5whys", "ishikawa", "other"] as const).map((m) => ({
              value: m,
              label: t(`quality.method.${m || "none"}`),
            }))}
          />
          <fieldset className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
            <legend className="mb-1 font-medium">{t("quality.form.causes")}</legend>
            {(["method", "machine", "manpower", "material", "environment", "measurement"] as const).map((c) => (
              <label key={c} className="flex items-center gap-1.5">
                <input type="checkbox" name="causes_5m" value={c} defaultChecked={nc.causes_5m.includes(c)} />
                {t(`quality.cause.${c}`)}
              </label>
            ))}
          </fieldset>
          <TextArea
            name="root_cause"
            rows={3}
            defaultValue={nc.root_cause}
            label={t("quality.form.rootCause")}
            error={analysis.err("root_cause")}
          />
          {nc.source === "customer" && (
            <TextArea
              name="customer_response"
              rows={2}
              defaultValue={nc.customer_response}
              label={t("quality.form.customerResponse")}
            />
          )}
          <button type="submit" className="btn-secondary justify-center" disabled={analysis.pending}>
            {t("quality.actions.save")}
          </button>
        </ActionForm>
      )}
      {can("add_action") && (
        <ActionForm action={plan.action} state={plan.state} className={SECTION} noValidate>
          <h2 className="font-medium">{t("quality.actions.addAction")}</h2>
          <FormAlert state={plan.state} />
          <Hidden values={{ nc: nc.id }} />
          <Select
            name="kind"
            label={t("quality.form.kind")}
            options={(["corrective", "preventive", "improvement"] as const).map((k) => ({
              value: k,
              label: t(`quality.kind.${k}`),
            }))}
          />
          <Field name="title" required label={t("quality.form.title")} error={plan.err("title")} />
          <Select
            picker
            name="owner_id"
            required
            label={t("quality.form.owner")}
            placeholder="—"
            options={members}
            error={plan.err("owner_id")}
          />
          <Field
            name="due_on"
            type="date"
            label={t("quality.form.dueOn")}
            hint={t("quality.form.dueOnHint")}
            error={plan.err("due_on")}
          />
          <button type="submit" className="btn-primary justify-center" disabled={plan.pending}>
            {t("quality.actions.addAction")}
          </button>
        </ActionForm>
      )}
      {(can("close_minor") || can("cancel")) && (
        <ActionForm
          action={step.action}
          state={step.state}
          className={SECTION}
          noValidate
          onSubmitCapture={(e) => {
            const act = ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value;
            const ask = act === "cancel" ? t("quality.cancelNcConfirm") : t("quality.closeMinorConfirm");
            if (!window.confirm(ask)) e.preventDefault();
          }}
        >
          <Hidden values={{ id: nc.id }} />
          {can("cancel") && (
            <Field id="nc-reason" name="reason" label={t("quality.form.cancelReason")} error={step.err("reason")} />
          )}
          <div className="flex flex-wrap gap-2">
            {can("close_minor") && (
              <button type="submit" name="action" value="close-minor" className="btn-secondary" disabled={step.pending}>
                {t("quality.actions.closeMinor")}
              </button>
            )}
            {can("cancel") && (
              <button
                type="submit"
                name="action"
                value="cancel"
                className="btn-secondary text-danger-text"
                disabled={step.pending}
              >
                {t("quality.actions.cancel")}
              </button>
            )}
          </div>
        </ActionForm>
      )}
    </div>
  );
}

/** A05–A07 — what the reader may do on one action (Django re-checks, RG04). */
export function ActionSteps({ id, allowed }: { id: string; allowed: string[] }) {
  const { t } = useT();
  const f = useForm(actionStep);
  if (allowed.length === 0) return null;
  const can = (a: string) => allowed.includes(a);
  return (
    <div className="flex flex-col gap-2">
      <FormAlert state={f.state} />
      {can("start") && (
        <ActionForm action={f.action} state={f.state} noValidate>
          <Hidden values={{ id, step: "start" }} />
          <button type="submit" className="btn-secondary h-8" disabled={f.pending}>
            {t("quality.actions.start")}
          </button>
        </ActionForm>
      )}
      {can("complete") && (
        <ActionForm action={f.action} state={f.state} className="flex flex-col gap-2" noValidate>
          <Hidden values={{ id, step: "complete" }} />
          <TextArea
            id={`result-${id}`}
            name="result"
            rows={2}
            label={t("quality.form.result")}
            error={f.err("result")}
          />
          <button type="submit" className="btn-primary h-8 self-start" disabled={f.pending}>
            {t("quality.actions.complete")}
          </button>
        </ActionForm>
      )}
      {can("verify") && (
        <ActionForm action={f.action} state={f.state} className="flex flex-col gap-2" noValidate>
          <Hidden values={{ id, step: "verify" }} />
          <TextArea
            id={`comment-${id}`}
            name="comment"
            rows={2}
            label={t("quality.form.verification")}
            error={f.err("comment")}
          />
          <div className="flex gap-2">
            <button type="submit" name="effective" value="true" className="btn-primary h-8" disabled={f.pending}>
              {t("quality.actions.effective")}
            </button>
            <button
              type="submit"
              name="effective"
              value="false"
              className="btn-secondary h-8 text-danger-text"
              disabled={f.pending}
            >
              {t("quality.actions.ineffective")}
            </button>
          </div>
        </ActionForm>
      )}
      {can("cancel") && (
        <ActionForm
          action={f.action}
          state={f.state}
          className="flex items-end gap-2"
          noValidate
          onSubmitCapture={(e) => {
            if (!window.confirm(t("quality.cancelActionConfirm"))) e.preventDefault();
          }}
        >
          <Hidden values={{ id, step: "cancel" }} />
          <Field
            id={`reason-${id}`}
            name="reason"
            label={t("quality.form.cancelReason")}
            className="flex-1"
            error={f.err("reason")}
          />
          <button type="submit" className="btn-secondary h-8 text-danger-text" disabled={f.pending}>
            {t("quality.actions.cancelAction")}
          </button>
        </ActionForm>
      )}
    </div>
  );
}

/** Preventive / improvement action without non-conformity (quality.manage). */
export function FreeActionForm({ entityId, members }: { entityId: number; members: Opt[] }) {
  const { t } = useT();
  const f = useForm(createAction);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <Select
        name="kind"
        label={t("quality.form.kind")}
        options={(["preventive", "improvement"] as const).map((k) => ({ value: k, label: t(`quality.kind.${k}`) }))}
      />
      <Field name="title" required label={t("quality.form.title")} error={f.err("title")} />
      <Select
        picker
        name="owner_id"
        required
        label={t("quality.form.owner")}
        placeholder="—"
        options={members}
        error={f.err("owner_id")}
      />
      <Field name="due_on" type="date" label={t("quality.form.dueOn")} error={f.err("due_on")} />
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("quality.actions.addAction")}
      </button>
    </ActionForm>
  );
}

export function ProcessForm({ entityId, members }: { entityId: number; members: Opt[] }) {
  const { t } = useT();
  const f = useForm(createProcess);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <div className="grid grid-cols-[6rem_1fr] gap-3">
        <Field name="code" required label={t("quality.form.code")} error={f.err("code")} />
        <Field name="name" required label={t("quality.form.name")} error={f.err("name")} />
      </div>
      <Select
        name="kind"
        label={t("quality.form.processKind")}
        options={(["management", "realisation", "support"] as const).map((k) => ({
          value: k,
          label: t(`quality.processKind.${k}`),
        }))}
      />
      <Select
        picker
        name="owner_id"
        label={t("quality.form.pilot")}
        placeholder="—"
        options={members}
        error={f.err("owner_id")}
      />
      <TextArea name="purpose" rows={2} label={t("quality.form.purpose")} />
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("quality.actions.create")}
      </button>
    </ActionForm>
  );
}

export function ObjectiveForm({ processId }: { processId: string }) {
  const { t } = useT();
  const f = useForm(createObjective);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-2" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ process: processId }} />
      <Field
        id={`obj-title-${processId}`}
        name="title"
        required
        label={t("quality.form.objective")}
        error={f.err("title")}
      />
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <Select
          id={`obj-dir-${processId}`}
          name="direction"
          label={t("quality.form.direction")}
          options={[
            { value: "up", label: "≥" },
            { value: "down", label: "≤" },
          ]}
        />
        <Field
          id={`obj-target-${processId}`}
          name="target"
          type="number"
          step="any"
          required
          label={t("quality.form.target")}
          error={f.err("target")}
        />
        <Field id={`obj-unit-${processId}`} name="unit_label" label={t("quality.form.unitLabel")} />
        <Select
          id={`obj-freq-${processId}`}
          name="frequency"
          label={t("quality.form.frequency")}
          options={(["monthly", "quarterly", "yearly"] as const).map((k) => ({
            value: k,
            label: t(`quality.frequency.${k}`),
          }))}
        />
      </div>
      <button type="submit" className="btn-secondary h-8 self-start" disabled={f.pending}>
        {t("quality.actions.addObjective")}
      </button>
    </ActionForm>
  );
}

export function MeasurementForm({ objectiveId }: { objectiveId: string }) {
  const { t } = useT();
  const f = useForm(recordMeasurement);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-wrap items-end gap-2" noValidate>
      <Hidden values={{ objective: objectiveId }} />
      <Field
        id={`m-end-${objectiveId}`}
        name="period_end"
        type="date"
        required
        label={t("quality.form.periodEnd")}
        error={f.err("period_end")}
      />
      <Field
        id={`m-val-${objectiveId}`}
        name="value"
        type="number"
        step="any"
        required
        label={t("quality.form.value")}
        className="w-28"
        error={f.err("value")}
      />
      <button type="submit" className="btn-secondary h-8" disabled={f.pending}>
        {t("quality.actions.record")}
      </button>
      {f.state.error && <p className="w-full text-xs text-danger-text">{f.state.error}</p>}
    </ActionForm>
  );
}

export function ReviewForm({ entityId }: { entityId: number }) {
  const { t } = useT();
  const f = useForm(createReview);
  return (
    <ActionForm action={f.action} state={f.state} className="flex flex-col gap-3" noValidate>
      <FormAlert state={f.state} />
      <Hidden values={{ entity_id: entityId }} />
      <Field name="title" required label={t("quality.form.title")} error={f.err("title")} />
      <Field name="held_on" type="date" required label={t("quality.form.heldOn")} error={f.err("held_on")} />
      <div className="grid grid-cols-2 gap-3">
        <Field name="period_start" type="date" required label={t("quality.form.periodStart")} />
        <Field name="period_end" type="date" required label={t("quality.form.periodEnd")} error={f.err("period_end")} />
      </div>
      <TextArea name="participants" rows={2} label={t("quality.form.participants")} />
      <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
        {t("quality.actions.prepare")}
      </button>
    </ActionForm>
  );
}

export function ReviewSteps({
  id,
  draft,
  participants,
  members,
}: {
  id: string;
  draft: boolean;
  participants: string;
  members: Opt[];
}) {
  const { t } = useT();
  const f = useForm(reviewStep);
  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={f.state} />
      {draft && (
        <ActionForm action={f.action} state={f.state} className={SECTION} noValidate>
          <Hidden values={{ id, step: "hold" }} />
          <TextArea name="participants" rows={2} defaultValue={participants} label={t("quality.form.participants")} />
          <TextArea
            name="conclusions"
            rows={4}
            required
            label={t("quality.form.conclusions")}
            error={f.err("conclusions")}
          />
          <button type="submit" className="btn-primary justify-center" disabled={f.pending}>
            {t("quality.actions.hold")}
          </button>
        </ActionForm>
      )}
      <ActionForm action={f.action} state={f.state} className={SECTION} noValidate>
        <h2 className="font-medium">{t("quality.review.addDecision")}</h2>
        <Hidden values={{ id, step: "decision" }} />
        <TextArea name="text" rows={2} required label={t("quality.form.decision")} error={f.err("text")} />
        <Select
          picker
          name="owner_id"
          label={t("quality.form.decisionOwner")}
          placeholder="—"
          options={members}
          hint={t("quality.form.decisionOwnerHint")}
        />
        <Field name="due_on" type="date" label={t("quality.form.dueOn")} />
        <button type="submit" className="btn-secondary justify-center" disabled={f.pending}>
          {t("quality.review.addDecision")}
        </button>
      </ActionForm>
    </div>
  );
}
