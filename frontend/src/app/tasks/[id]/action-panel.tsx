"use client";

import Link from "next/link";
import { useActionState } from "react";
import { CheckCheck, ListPlus, Play, RotateCcw, Send, XCircle } from "lucide-react";

import { ActionForm, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { Member, TaskRow, UnitRow } from "@/lib/api";

import { taskTransition } from "../actions";

/** A03, A05–A08 — only the actions listed by the API are shown; Django re-checks them. */
export function TaskActionPanel({ task, members, units }: { task: TaskRow; members: Member[]; units: UnitRow[] }) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(taskTransition, {});
  const can = (a: string) => task.allowed_actions?.includes(a as never);
  const err = (f: string) => fieldError(state, f);
  const any = ["start", "complete", "reopen", "assign", "cancel", "add_subtask"].some(can);

  if (!any) {
    return (
      <div className="flex flex-col gap-3">
        <FormAlert state={state} />
        <p className="text-sm text-muted">{t("tasks.actions.none")}</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <FormAlert state={state} />
      {(can("start") || can("complete") || can("reopen")) && (
        <ActionForm action={action} state={state} className="flex flex-col gap-2" noValidate>
          <input type="hidden" name="id" value={task.id} />
          {can("start") && (
            <button type="submit" name="action" value="start" className="btn-primary justify-center" disabled={pending}>
              <Play className="size-4" aria-hidden /> {t("tasks.actions.start")}
            </button>
          )}
          {can("complete") && (
            <button
              type="submit"
              name="action"
              value="complete"
              className="btn-primary justify-center"
              disabled={pending}
            >
              <CheckCheck className="size-4" aria-hidden /> {t("tasks.actions.complete")}
            </button>
          )}
          {can("reopen") && (
            <button
              type="submit"
              name="action"
              value="reopen"
              className="btn-secondary justify-center"
              disabled={pending}
            >
              <RotateCcw className="size-4" aria-hidden /> {t("tasks.actions.reopen")}
            </button>
          )}
        </ActionForm>
      )}
      {can("add_subtask") && (
        <Link href={`/tasks/new?parent=${task.id}`} className="btn-secondary justify-center">
          <ListPlus className="size-4" aria-hidden /> {t("tasks.actions.addSubtask")}
        </Link>
      )}
      {can("assign") && (
        <ActionForm action={action} state={state} className="flex flex-col gap-3 border-t border-line pt-4" noValidate>
          <input type="hidden" name="id" value={task.id} />
          <input type="hidden" name="action" value="assign" />
          <Select
            picker
            name="assignee_id"
            label={t("tasks.form.assignee")}
            placeholder={t("tasks.form.nobody")}
            defaultValue={task.assignee_id ?? ""}
            error={err("assignee")}
            options={members.map((m) => ({ value: m.id, label: m.name }))}
          />
          <Select
            name="unit_id"
            label={t("tasks.form.unit")}
            placeholder={t("tasks.form.noUnit")}
            defaultValue={task.unit_id ?? ""}
            error={err("unit")}
            options={units.map((u) => ({ value: u.id, label: u.name }))}
          />
          <button type="submit" className="btn-secondary justify-center" disabled={pending}>
            <Send className="size-4" aria-hidden /> {t("tasks.actions.assign")}
          </button>
        </ActionForm>
      )}
      {can("cancel") && (
        <details className="border-t border-line pt-4">
          <summary className="cursor-pointer text-sm font-medium text-muted hover:text-fg">
            {t("tasks.actions.cancel")}
          </summary>
          <ActionForm action={action} state={state} className="mt-3 flex flex-col gap-3" noValidate>
            <input type="hidden" name="id" value={task.id} />
            <input type="hidden" name="action" value="cancel" />
            <TextArea name="reason" label={t("tasks.actions.reason")} required rows={2} error={err("cancel_reason")} />
            <button type="submit" className="btn-secondary justify-center" disabled={pending}>
              <XCircle className="size-4" aria-hidden /> {t("tasks.actions.confirm")}
            </button>
          </ActionForm>
        </details>
      )}
    </div>
  );
}
