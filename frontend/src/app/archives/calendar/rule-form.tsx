"use client";

import { useActionState } from "react";
import { Pencil, Plus, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";
import { useT } from "@/i18n/client";
import type { RetentionRuleRow } from "@/lib/api";

import { saveRule } from "../actions";

/** Create (no `rule`) or edit a rule of the retention schedule, in a dialog. */
export function RuleDialog({ entityId, rule }: { entityId: number; rule?: RetentionRuleRow }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveRule, {});
  const err = (f: string) => fieldError(state, f);
  const key = rule ? `r${rule.id}-` : "new-rule-";
  return (
    <FormDialog
      tone={rule ? "secondary" : "primary"}
      done={state.ok}
      label={
        rule ? (
          <>
            <Pencil className="size-4" aria-hidden />
            <span className="sr-only">
              {t("archives.schedule.edit")} {rule.code}
            </span>
          </>
        ) : (
          <>
            <Plus className="size-4" aria-hidden /> {t("archives.schedule.add")}
          </>
        )
      }
    >
      <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
        <div className="sm:col-span-2">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="entity_id" value={entityId} />
        {rule && <input type="hidden" name="id" value={rule.id} />}
        <Field
          name="code"
          id={`${key}code`}
          label={t("archives.schedule.code")}
          required
          defaultValue={rule?.code}
          error={err("code")}
        />
        <Field
          name="title"
          id={`${key}title`}
          label={t("archives.schedule.ruleTitle")}
          required
          defaultValue={rule?.title}
          error={err("title")}
        />
        <Field
          name="retention_years"
          id={`${key}years`}
          label={t("archives.plan.retention")}
          type="number"
          min={0}
          required
          hint={t("archives.plan.retentionHint")}
          defaultValue={rule?.retention_years ?? ""}
          error={err("retention_years")}
        />
        <Select
          name="final_action"
          id={`${key}final`}
          label={t("archives.plan.finalAction")}
          required
          defaultValue={rule?.final_action ?? ""}
          placeholder={rule ? undefined : "—"}
          error={err("final_action")}
          options={(["destroy", "keep", "review"] as const).map((a) => ({
            value: a,
            label: t(`archives.finalAction.${a}`),
          }))}
        />
        <div className="sm:col-span-2">
          <Field
            name="legal_reference"
            id={`${key}legal`}
            label={t("archives.schedule.legalReference")}
            hint={t("archives.schedule.legalReferenceHint")}
            defaultValue={rule?.legal_reference}
            error={err("legal_reference")}
          />
        </div>
        <div className="sm:col-span-2">
          <TextArea
            name="legal_text"
            id={`${key}text`}
            label={t("archives.schedule.legalText")}
            rows={3}
            defaultValue={rule?.legal_text}
            error={err("legal_text")}
          />
        </div>
        <div className="sm:col-span-2">
          <TextArea
            name="notes"
            id={`${key}notes`}
            label={t("archives.schedule.notes")}
            rows={2}
            defaultValue={rule?.notes}
            error={err("notes")}
          />
        </div>
        <label className="flex items-center gap-2 text-sm sm:col-span-2">
          <input
            type="checkbox"
            name="is_active"
            defaultChecked={rule?.is_active ?? true}
            className="size-4 accent-primary-600"
          />
          {t("archives.plan.active")}
        </label>
        <div className="flex justify-end sm:col-span-2">
          <button type="submit" className="btn-primary px-6" disabled={pending}>
            <Save className="size-4" aria-hidden /> {t("archives.plan.save")}
          </button>
        </div>
      </ActionForm>
    </FormDialog>
  );
}
