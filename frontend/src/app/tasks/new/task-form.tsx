"use client";

import Link from "next/link";
import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { Member, TaskRow, UnitRow } from "@/lib/api";

import { createTask, updateTask } from "../actions";

const PRIORITIES = ["low", "normal", "high"] as const;

/** A01 create, A02 subtask (`parent`), or A04 edit (`task`). */
export function TaskForm({
  entityId,
  members,
  units,
  parent,
  task,
  defaultAssignee,
}: {
  entityId: number;
  members: Member[];
  units: UnitRow[];
  parent?: TaskRow | null;
  task?: TaskRow;
  defaultAssignee?: number;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(task ? updateTask : createTask, {});
  const err = (f: string) => fieldError(state, f);
  const title = task
    ? t("tasks.edit.title")
    : parent
      ? t("tasks.form.titleSub", { title: parent.title })
      : t("tasks.form.titleNew");
  const cancel = task ? `/tasks/${task.id}` : parent ? `/tasks/${parent.id}` : "/tasks";

  return (
    <ActionForm action={action} state={state} className="card flex flex-col gap-6 p-6" noValidate>
      <h1 className="text-2xl font-medium">{title}</h1>
      <FormAlert state={state} />
      {task ? (
        <input type="hidden" name="id" value={task.id} />
      ) : (
        <>
          <input type="hidden" name="entity_id" value={entityId} />
          {parent && <input type="hidden" name="parent_id" value={parent.id} />}
        </>
      )}
      <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
        <Field
          name="title"
          label={t("tasks.form.title")}
          required
          className="sm:col-span-2"
          defaultValue={task?.title}
          error={err("title")}
        />
        {!task && (
          <>
            <Select
              picker
              name="assignee_id"
              label={t("tasks.form.assignee")}
              placeholder={t("tasks.form.nobody")}
              defaultValue={defaultAssignee ?? ""}
              error={err("assignee_id")}
              hint={t("tasks.form.assignHint")}
              options={members.map((m) => ({ value: m.id, label: m.name }))}
            />
            <Select
              name="unit_id"
              label={t("tasks.form.unit")}
              placeholder={t("tasks.form.noUnit")}
              defaultValue={parent?.unit_id ?? ""}
              error={err("unit_id")}
              options={units.map((u) => ({ value: u.id, label: u.name }))}
            />
          </>
        )}
        <Field
          name="due_on"
          label={t("tasks.form.due")}
          type="date"
          defaultValue={task?.due_on ?? ""}
          error={err("due_on")}
        />
        <Select
          name="priority"
          label={t("tasks.form.priority")}
          defaultValue={task?.priority ?? "normal"}
          error={err("priority")}
          options={PRIORITIES.map((p) => ({ value: p, label: t(`tasks.priority.${p}`) }))}
        />
        <TextArea
          name="description"
          label={t("tasks.form.description")}
          className="sm:col-span-2"
          defaultValue={task?.description}
          error={err("description")}
        />
      </div>
      <div className="flex justify-end gap-2">
        <Link href={cancel} className="btn-secondary">
          {t("common.cancel")}
        </Link>
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {pending ? t("common.saving") : t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
