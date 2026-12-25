"use client";

import { useActionState } from "react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { DialogSlot } from "@/components/dialog-slot";
import { useT } from "@/i18n/client";
import type { Member } from "@/lib/api";
import type { WorkOrderDetail } from "@/lib/maintenance";

import { workOrderAction } from "../../actions";

type Opt = { value: number; label: string }[];

/** Only the transitions listed by the API are shown (docs/05-etats.md); Django re-checks each one. */
export function WorkOrderPanel({
  wo,
  members,
  modes,
  causes,
  remedies,
}: {
  wo: WorkOrderDetail;
  members: Member[];
  modes: Opt;
  causes: Opt;
  remedies: Opt;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(workOrderAction, {});
  const can = (a: string) => wo.allowed_actions.includes(a as never);
  const err = (f: string) => fieldError(state, f);
  const section = "flex flex-col gap-3 border-t border-line pt-4 first:border-0 first:pt-0";

  if (wo.allowed_actions.length === 0) {
    return <p className="text-sm text-muted">{t("maintenance.noAction")}</p>;
  }
  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />

      {can("plan") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <Hidden id={wo.id} act="plan" />
          <Select
            picker
            name="technician_id"
            label={t("maintenance.form.technician")}
            required
            placeholder="—"
            defaultValue={wo.technician_id ?? ""}
            options={members.map((m) => ({ value: m.id, label: m.name }))}
            error={err("technician_id")}
          />
          <Field
            name="planned_start"
            type="datetime-local"
            required
            label={t("maintenance.form.plannedStart")}
            error={err("planned_start")}
          />
          <button type="submit" className="btn-primary justify-center" disabled={pending}>
            {t("maintenance.actions.plan")}
          </button>
        </ActionForm>
      )}

      {(can("start") || can("resume") || can("validate")) && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <input type="hidden" name="id" value={wo.id} />
          {(["start", "resume", "validate"] as const).filter(can).map((a) => (
            <button
              key={a}
              type="submit"
              name="action"
              value={a}
              className="btn-primary justify-center"
              disabled={pending}
            >
              {t(`maintenance.actions.${a}`)}
            </button>
          ))}
        </ActionForm>
      )}

      {can("record") && wo.operations.some((o) => !o.done) && (
        <div className={section}>
          <p className="text-sm font-medium">{t("maintenance.operations")}</p>
          {wo.operations
            .filter((o) => !o.done)
            .map((op) => (
              <ActionForm key={op.id} action={action} state={state} className="flex items-end gap-2" noValidate>
                <Hidden id={wo.id} act="record" />
                <input type="hidden" name="op" value={op.id} />
                <input type="hidden" name="done" value="true" />
                {op.expects_measure ? (
                  <Field id={`m-${op.id}`} name="measure" label={op.label} className="flex-1" error={err("measure")} />
                ) : (
                  <span className="flex-1 text-sm">{op.label}</span>
                )}
                <button type="submit" className="btn-secondary h-8" disabled={pending}>
                  {t("maintenance.actions.markDone")}
                </button>
              </ActionForm>
            ))}
        </div>
      )}

      {(can("update") || can("record")) && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <Hidden id={wo.id} act="operations" />
          <Field id="op-label" name="label" label={t("maintenance.form.newOperation")} error={err("label")} />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            {t("maintenance.actions.addOperation")}
          </button>
        </ActionForm>
      )}

      {can("record") && (
        <ActionForm action={action} state={state} className={section} noValidate>
          <Hidden id={wo.id} act="labor" />
          <Field name="minutes" type="number" min={1} label={t("maintenance.form.minutes")} error={err("minutes")} />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            {t("maintenance.actions.addLabor")}
          </button>
        </ActionForm>
      )}

      {can("complete") && (
        <div className={section}>
          <DialogSlot label={`${t("maintenance.actions.complete")}…`} icon={false}>
            <ActionForm action={action} state={state} className="flex flex-col gap-3" noValidate>
              <FormAlert state={state} />
              <Hidden id={wo.id} act="complete" />
              <TextArea name="report" label={t("maintenance.form.report")} required error={err("report")} />
              {wo.kind === "corrective" && (
                <>
                  <Select
                    name="failure_mode_id"
                    label={t("maintenance.form.failureMode")}
                    placeholder="—"
                    options={modes}
                    error={err("failure_mode_id")}
                  />
                  <Select
                    name="failure_cause_id"
                    label={t("maintenance.form.failureCause")}
                    placeholder="—"
                    options={causes}
                    error={err("failure_cause_id")}
                  />
                  <Select
                    name="remedy_id"
                    label={t("maintenance.form.remedy")}
                    placeholder="—"
                    options={remedies}
                    error={err("remedy_id")}
                  />
                </>
              )}
              {wo.kind === "regulatory" && (
                <>
                  <Select
                    name="inspection_result"
                    label={t("maintenance.form.inspectionResult")}
                    placeholder="—"
                    options={[
                      { value: "compliant", label: t("maintenance.compliant") },
                      { value: "non_compliant", label: t("maintenance.nonCompliant") },
                    ]}
                    error={err("inspection_result")}
                  />
                  <Field
                    name="certificate_ref"
                    label={t("maintenance.form.certificate")}
                    error={err("certificate_ref")}
                  />
                </>
              )}
              <Field
                name="downtime_minutes"
                type="number"
                min={0}
                label={t("maintenance.form.downtime")}
                hint={t("maintenance.form.downtimeHint")}
                error={err("downtime_minutes")}
              />
              {err("operations") && <p className="text-sm text-danger-text">{err("operations")}</p>}
              <button type="submit" className="btn-primary justify-center" disabled={pending}>
                {t("maintenance.actions.complete")}
              </button>
            </ActionForm>
          </DialogSlot>
        </div>
      )}

      {(["hold", "reopen", "cancel"] as const).some(can) && (
        <div className={`${section} flex-row flex-wrap`}>
          {(["hold", "reopen", "cancel"] as const).filter(can).map((a) => (
            <DialogSlot key={a} label={t(`maintenance.actions.${a}`)} icon={false} tone="secondary">
              <ActionForm
                action={action}
                state={state}
                className="flex flex-col gap-3"
                noValidate
                onSubmitCapture={(e) => {
                  if (a === "cancel" && !window.confirm(t("maintenance.cancelConfirm", { number: wo.number })))
                    e.preventDefault();
                }}
              >
                <FormAlert state={state} />
                <Hidden id={wo.id} act={a} />
                <Field
                  id={`reason-${a}`}
                  name="reason"
                  required
                  label={t("maintenance.form.reason")}
                  error={err("reason")}
                />
                <button
                  type="submit"
                  className={`btn-secondary justify-center ${a === "cancel" ? "text-danger" : ""}`}
                  disabled={pending}
                >
                  {t(`maintenance.actions.${a}`)}
                </button>
              </ActionForm>
            </DialogSlot>
          ))}
        </div>
      )}
    </div>
  );
}

function Hidden({ id, act }: { id: string; act: string }) {
  return (
    <>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="action" value={act} />
    </>
  );
}
