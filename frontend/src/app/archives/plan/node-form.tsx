"use client";

import { useActionState } from "react";
import { Pencil, Plus, Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";
import { useT } from "@/i18n/client";
import type { FilingNodeRow, RetentionRuleRow } from "@/lib/api";

import { saveNode } from "../actions";

/**
 * A01 — create (no `node`) or edit a heading, in a dialog. The retention rule is optional and comes from
 * the retention schedule: without one the heading follows its parent's rule.
 */
export function NodeDialog({
  entityId,
  plan,
  rules,
  node,
}: {
  entityId: number;
  plan: FilingNodeRow[];
  rules: RetentionRuleRow[];
  node?: FilingNodeRow;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(saveNode, {});
  const err = (f: string) => fieldError(state, f);
  const key = node ? `n${node.id}-` : "new-";
  return (
    <FormDialog
      tone={node ? "secondary" : "primary"}
      done={state.ok}
      label={
        node ? (
          <>
            <Pencil className="size-4" aria-hidden />
            <span className="sr-only">
              {t("archives.plan.edit")} {node.code}
            </span>
          </>
        ) : (
          <>
            <Plus className="size-4" aria-hidden /> {t("archives.plan.add")}
          </>
        )
      }
    >
      <ActionForm action={action} state={state} className="grid gap-3 sm:grid-cols-2" noValidate>
        <div className="sm:col-span-2">
          <FormAlert state={state} />
        </div>
        <input type="hidden" name="entity_id" value={entityId} />
        {node && <input type="hidden" name="id" value={node.id} />}
        <Field
          name="code"
          id={`${key}code`}
          label={t("archives.plan.code")}
          required
          defaultValue={node?.code}
          error={err("code")}
        />
        <Field
          name="title"
          id={`${key}title`}
          label={t("archives.plan.heading")}
          required
          defaultValue={node?.title}
          error={err("title")}
        />
        <Select
          name="parent_id"
          id={`${key}parent`}
          label={t("archives.plan.parent")}
          placeholder={t("archives.plan.none")}
          defaultValue={node?.parent_id ?? ""}
          error={err("parent")}
          picker
          options={plan.filter((n) => n.id !== node?.id).map((n) => ({ value: n.id, label: `${n.code} — ${n.title}` }))}
        />
        <Select
          name="retention_rule_id"
          id={`${key}rule`}
          label={t("archives.plan.rule")}
          placeholder={t("archives.plan.inheritRule")}
          defaultValue={node?.retention_rule_id ?? ""}
          error={err("retention_rule")}
          hint={t("archives.plan.ruleHint")}
          options={rules
            .filter((r) => r.is_active || r.id === node?.retention_rule_id)
            .map((r) => ({ value: r.id, label: `${r.code} — ${r.title}` }))}
        />
        <label className="flex items-center gap-2 text-sm sm:col-span-2">
          <input
            type="checkbox"
            name="is_active"
            defaultChecked={node?.is_active ?? true}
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
