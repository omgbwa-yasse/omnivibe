"use client";

import { useActionState } from "react";
import { Check } from "lucide-react";

import type { FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import { taskTransition } from "@/app/tasks/actions";

/** Tick a task as done (or reopen it) from any list (project, tasks): 32 px checkbox, the result shows at once. */
export function TaskCheck({ taskId, status, title }: { taskId: string; status: string; title: string }) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(taskTransition, {});
  const done = status === "done";
  if (status === "cancelled") return <span className="size-8" aria-hidden />;
  return (
    <form action={formAction} className="flex items-center">
      <input type="hidden" name="id" value={taskId} />
      <input type="hidden" name="action" value={done ? "reopen" : "complete"} />
      <button
        type="submit"
        role="checkbox"
        aria-checked={done}
        aria-label={t(done ? "projects.tasks.reopenNamed" : "projects.tasks.completeNamed", { title })}
        title={state.error ?? t(done ? "projects.tasks.reopen" : "projects.tasks.complete")}
        disabled={pending}
        className="grid size-8 place-items-center rounded-md hover:bg-gray-100 dark:hover:bg-gray-800"
      >
        <span
          className={`grid size-5 place-items-center rounded border-2 ${
            done ? "border-success bg-success text-white" : "border-gray-400"
          } ${pending ? "opacity-50" : ""} ${state.error ? "border-danger" : ""}`}
        >
          {(done || pending) && <Check className="size-3.5" aria-hidden strokeWidth={3} />}
        </span>
      </button>
    </form>
  );
}
