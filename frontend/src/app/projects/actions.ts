"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import {
  milestoneAction,
  projectAction,
  projectMilestones,
  request,
  type ProjectMilestoneRow,
  type ProjectRow,
} from "@/lib/api";

const text = (form: FormData, key: string) => String(form.get(key) ?? "").trim();
const number = (form: FormData, key: string) => {
  const value = text(form, key);
  return value === "" ? null : Number(value);
};

/** A01 — create a draft project; the API generates the code. */
export async function createProject(_prev: FormState, form: FormData): Promise<FormState> {
  const data: Record<string, unknown> = {
    entity_id: Number(form.get("entity_id")),
    name: text(form, "name"),
    description: text(form, "description"),
    start_date: text(form, "start_date"),
    end_date: text(form, "end_date"),
    manager_id: number(form, "manager_id"),
    carrying_unit_id: number(form, "carrying_unit_id"),
    budget_amount: text(form, "budget_amount") || "0",
  };
  const currency = text(form, "currency");
  if (currency) data.currency = currency;
  let id: string;
  try {
    id = (await request<ProjectRow>("POST", "/projects/projects", data)).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/projects/${id}`);
}

/** A02 — edit the descriptive fields of an open project. */
export async function updateProject(_prev: FormState, form: FormData): Promise<FormState> {
  const id = text(form, "id");
  const data = {
    name: text(form, "name"),
    description: text(form, "description"),
    start_date: text(form, "start_date"),
    end_date: text(form, "end_date"),
    manager_id: number(form, "manager_id"),
    carrying_unit_id: number(form, "carrying_unit_id"),
  };
  try {
    await request<ProjectRow>("PATCH", `/projects/projects/${encodeURIComponent(id)}`, data);
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/projects/${id}`);
}

/** A02 — planned budget. */
export async function setBudget(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  const data: Record<string, unknown> = { budget_amount: text(form, "budget_amount") || "0" };
  const currency = text(form, "currency");
  if (currency) data.currency = currency;
  try {
    await request<ProjectRow>("POST", `/projects/projects/${encodeURIComponent(id)}/budget`, data);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}

/** A09 — a real expense line. */
export async function recordExpense(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  try {
    await request("POST", `/projects/projects/${encodeURIComponent(id)}/expenses`, {
      incurred_on: text(form, "incurred_on") || null,
      label: text(form, "label"),
      amount: text(form, "amount"),
      category: text(form, "category"),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}

/** A03 — add a member (the manager is added automatically at creation). */
export async function addMember(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  try {
    await request("POST", `/projects/projects/${encodeURIComponent(id)}/members`, {
      user_id: number(form, "user_id"),
      role: text(form, "role") || "member",
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}

/** A03 — remove a member (the API refuses the manager). */
export async function removeMember(form: FormData): Promise<void> {
  const id = String(form.get("id") ?? "");
  await request("DELETE", `/projects/projects/${encodeURIComponent(id)}/members/${Number(form.get("user_id"))}`);
  refresh();
}

/** A05 — add a milestone at the end of the list. */
export async function createMilestone(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  try {
    await request<ProjectMilestoneRow>("POST", `/projects/projects/${encodeURIComponent(id)}/milestones`, {
      name: text(form, "name"),
      due_date: text(form, "due_date"),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}

/** A06 — reached or missed. */
export async function markMilestone(form: FormData): Promise<void> {
  const id = String(form.get("milestone_id") ?? "");
  const status = form.get("status") === "missed" ? "missed" : "reached";
  await milestoneAction(id, status);
  refresh();
}

/** A07 — move a milestone one place up or down. */
export async function moveMilestone(form: FormData): Promise<void> {
  const projectId = String(form.get("project_id") ?? "");
  const milestoneId = String(form.get("milestone_id") ?? "");
  const direction = form.get("direction") === "up" ? -1 : 1;
  const milestones = await projectMilestones(projectId);
  const index = milestones.findIndex((m) => m.id === milestoneId);
  const target = index + direction;
  if (index < 0 || target < 0 || target >= milestones.length) return;
  const ids = milestones.map((m) => m.id);
  [ids[index], ids[target]] = [ids[target], ids[index]];
  await request("POST", `/projects/projects/${encodeURIComponent(projectId)}/milestones/reorder`, {
    milestone_ids: ids,
  });
  refresh();
}

/** A06 — create a task of module 12 and link it to the project. */
export async function createProjectTask(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  try {
    await request("POST", `/projects/projects/${encodeURIComponent(id)}/tasks`, {
      title: text(form, "title"),
      description: text(form, "description"),
      due_on: text(form, "due_on") || null,
      assignee_id: number(form, "assignee_id"),
      unit_id: number(form, "unit_id"),
      priority: text(form, "priority") || "normal",
      milestone_id: text(form, "milestone_id") || null,
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}

/** A06 — link an existing task of the same entity. */
export async function linkTask(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  try {
    await request("POST", `/projects/projects/${encodeURIComponent(id)}/tasks/link`, {
      task_id: text(form, "task_id"),
      milestone_id: text(form, "milestone_id") || null,
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}

/** A06 — remove the link; the task itself stays in module 12. */
export async function unlinkTask(form: FormData): Promise<void> {
  const id = String(form.get("id") ?? "");
  await request("DELETE", `/projects/projects/${encodeURIComponent(id)}/tasks/${Number(form.get("link_id"))}`);
  refresh();
}

/** A04, A11–A14 — transitions of docs/03-etats.md. */
export async function projectTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const { t } = await getT();
  const id = text(form, "id");
  const action = text(form, "action");
  try {
    if (action === "activate" || action === "resume" || action === "close") {
      await projectAction(id, action);
    } else if (action === "hold" || action === "cancel") {
      await projectAction(id, action, { reason: text(form, "reason") });
    } else {
      return { error: t("errors.generic") };
    }
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: t("projects.actions.done") };
}
