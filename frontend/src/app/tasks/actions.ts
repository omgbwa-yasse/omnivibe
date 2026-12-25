"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { Task, request, taskAction, type TaskRow } from "@/lib/api";

const nullIfEmpty = (o: Record<string, unknown>, keys: string[]) => {
  for (const k of keys) if (o[k] === "") o[k] = null;
  return o;
};

/** A01 — create; A02 — with `parent_id`, a subtask. */
export async function createTask(_prev: FormState, form: FormData): Promise<FormState> {
  const data = nullIfEmpty(
    formObject(form, [
      "entity_id",
      "title",
      "description",
      "priority",
      "due_on",
      "assignee_id",
      "unit_id",
      "parent_id",
    ]),
    ["due_on", "assignee_id", "unit_id", "parent_id"],
  );
  let id: string;
  try {
    id = String((await Task.create(data)).toJSON().id);
  } catch (err) {
    return toFormState(err);
  }
  redirect(data.parent_id ? `/tasks/${data.parent_id}` : `/tasks/${id}`);
}

/** A04 — edit. */
export async function updateTask(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const changes = nullIfEmpty(formObject(form, ["title", "description", "priority", "due_on"]), ["due_on"]);
  try {
    await request<TaskRow>("PATCH", `/tasks/${encodeURIComponent(id)}`, changes);
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/tasks/${id}`);
}

const TRANSITIONS = {
  start: () => ({}),
  complete: () => ({}),
  reopen: () => ({}),
  cancel: (f: FormData) => ({ reason: String(f.get("reason") ?? "") }),
  assign: (f: FormData) =>
    nullIfEmpty({ assignee_id: String(f.get("assignee_id") ?? ""), unit_id: String(f.get("unit_id") ?? "") }, [
      "assignee_id",
      "unit_id",
    ]),
} as const;

/** A03, A05–A08 — the button's `action` value names the transition (ids travel in hidden fields). */
export async function taskTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const action = String(form.get("action") ?? "") as keyof typeof TRANSITIONS;
  const { t } = await getT();
  if (!(action in TRANSITIONS)) return { error: t("errors.generic") };
  try {
    await taskAction(id, action, TRANSITIONS[action](form));
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("tasks.actions.done") };
}

/** Board and list buttons: one transition without a form state (start / complete). */
export async function quickTransition(form: FormData) {
  const id = String(form.get("id") ?? "");
  const action = String(form.get("action") ?? "");
  if (action === "start" || action === "complete") {
    try {
      await taskAction(id, action);
    } catch {
      // The card simply stays where it was; the record page explains why.
    }
  }
  refresh();
}
