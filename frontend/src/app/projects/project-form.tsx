"use client";

import Link from "next/link";
import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { Member, ProjectRow, UnitRow } from "@/lib/api";

import { createProject, updateProject } from "./actions";

/** A01 create or A02 edit. The budget of an existing project has its own action (A02). */
export function ProjectForm({
  entityId,
  members,
  units,
  project,
  defaultManagerId,
  defaultCurrency,
}: {
  entityId: number;
  members: Member[];
  units: UnitRow[];
  project?: ProjectRow;
  defaultManagerId?: number;
  defaultCurrency: string;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(project ? updateProject : createProject, {});
  const err = (field: string) => fieldError(state, field);

  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <h1 className="text-2xl font-medium">{project ? t("projects.edit.title") : t("projects.new")}</h1>
      <FormAlert state={state} />
      {project ? (
        <input type="hidden" name="id" value={project.id} />
      ) : (
        <input type="hidden" name="entity_id" value={entityId} />
      )}

      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field
          name="name"
          label={t("projects.field.name")}
          required
          className="sm:col-span-2"
          defaultValue={project?.name}
          error={err("name")}
        />
        <TextArea
          name="description"
          label={t("projects.field.description")}
          className="sm:col-span-2"
          defaultValue={project?.description}
          error={err("description")}
        />
        <Field
          name="start_date"
          label={t("projects.field.start")}
          type="date"
          required
          defaultValue={project?.start_date}
          error={err("start_date")}
        />
        <Field
          name="end_date"
          label={t("projects.field.end")}
          type="date"
          required
          defaultValue={project?.end_date}
          error={err("end_date")}
        />
        <Select
          picker
          name="manager_id"
          label={t("projects.field.manager")}
          placeholder={t("projects.field.me")}
          defaultValue={project?.manager_id ?? defaultManagerId ?? ""}
          error={err("manager_id")}
          options={members.map((m) => ({ value: m.id, label: m.name }))}
        />
        <Select
          name="carrying_unit_id"
          label={t("projects.field.unit")}
          placeholder={t("projects.field.noUnit")}
          defaultValue={project?.carrying_unit_id ?? ""}
          error={err("carrying_unit_id")}
          options={units.map((u) => ({ value: u.id, label: u.name }))}
        />
        {!project && (
          <>
            <Field
              name="budget_amount"
              label={t("projects.field.budget")}
              type="number"
              min="0"
              step="0.01"
              defaultValue="0"
              error={err("budget_amount")}
              hint={t("projects.field.budgetHint")}
            />
            <Field
              name="currency"
              label={t("projects.field.currency")}
              maxLength={3}
              defaultValue={defaultCurrency}
              error={err("currency")}
            />
          </>
        )}
      </div>

      <div className="flex justify-end gap-2">
        <Link href={project ? `/projects/${project.id}` : "/projects"} className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {pending ? t("common.saving") : t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
