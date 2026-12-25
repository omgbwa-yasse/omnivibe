"use client";

import { useActionState, useEffect, useRef } from "react";
import { Ban, CircleCheck, Link2, Pause, Play, Plus, SlidersHorizontal, Wallet, X } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { FormDialog } from "@/components/form-dialog";
import { useT } from "@/i18n/client";
import type { Member, ProjectMilestoneRow, ProjectRow, TaskRow, UnitRow } from "@/lib/api";

import {
  addMember,
  createMilestone,
  createProjectTask,
  linkTask,
  projectTransition,
  unlinkTask,
  recordExpense,
  setBudget,
} from "../actions";

const can = (project: ProjectRow, action: string) => project.allowed_actions?.includes(action as never) ?? false;

/** A04, A11–A14 — one button per transition the API allows. */
export function TransitionPanel({ project }: { project: ProjectRow }) {
  const { t } = useT();
  const actions = ["activate", "hold", "resume", "close", "cancel"].filter((a) => can(project, a));
  if (actions.length === 0) return null;

  return (
    <section className="card p-4" aria-labelledby="project-actions">
      <h2 id="project-actions" className="mb-3 font-medium">
        {t("projects.actions.title")}
      </h2>
      <div className="flex flex-col gap-2">
        {can(project, "activate") && (
          <TransitionButton
            id={project.id}
            action="activate"
            label={t("projects.actions.activate")}
            icon={<Play className="size-4" aria-hidden />}
          />
        )}
        {can(project, "resume") && (
          <TransitionButton
            id={project.id}
            action="resume"
            label={t("projects.actions.resume")}
            icon={<Play className="size-4" aria-hidden />}
          />
        )}
        {can(project, "close") && (
          <TransitionButton
            id={project.id}
            action="close"
            label={t("projects.actions.close")}
            icon={<CircleCheck className="size-4" aria-hidden />}
          />
        )}
        {can(project, "hold") && (
          <ReasonForm
            id={project.id}
            action="hold"
            label={t("projects.actions.hold")}
            field={t("projects.actions.holdReason")}
            icon={<Pause className="size-4" aria-hidden />}
          />
        )}
        {can(project, "cancel") && (
          <ReasonForm
            id={project.id}
            action="cancel"
            label={t("projects.actions.cancel")}
            field={t("projects.actions.cancelReason")}
            icon={<Ban className="size-4" aria-hidden />}
          />
        )}
      </div>
    </section>
  );
}

function TransitionButton({
  id,
  action,
  label,
  icon,
}: {
  id: string;
  action: "activate" | "resume" | "close";
  label: string;
  icon: React.ReactNode;
}) {
  const [state, formAction, pending] = useActionState<FormState, FormData>(projectTransition, {});
  return (
    <ActionForm action={formAction} state={state}>
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="action" value={action} />
      <FormAlert state={state} />
      <button type="submit" className="btn-secondary w-full justify-start" disabled={pending}>
        {icon} {label}
      </button>
    </ActionForm>
  );
}

function ReasonForm({
  id,
  action,
  label,
  field,
  icon,
}: {
  id: string;
  action: "hold" | "cancel";
  label: string;
  field: string;
  icon: React.ReactNode;
}) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(projectTransition, {});
  return (
    <FormDialog
      label={
        <>
          {icon} {label}
        </>
      }
      tone="secondary"
      done={state.ok}
    >
      <ActionForm action={formAction} state={state} className="flex flex-col gap-2">
        <input type="hidden" name="id" value={id} />
        <input type="hidden" name="action" value={action} />
        <FormAlert state={state} />
        <Field name="reason" label={field} required error={fieldError(state, "reason")} />
        <button type="submit" className="btn-secondary justify-start" disabled={pending}>
          {icon} {label}
        </button>
        <p className="text-xs text-muted">{t("projects.actions.reasonHint")}</p>
      </ActionForm>
    </FormDialog>
  );
}

/** A02 — planned budget. */
export function BudgetForm({ project }: { project: ProjectRow }) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(setBudget, {});
  if (!can(project, "change_budget")) return null;
  return (
    <FormDialog
      label={
        <>
          <Wallet className="size-4" aria-hidden /> {t("projects.budget.save")}
        </>
      }
      tone="secondary"
      done={state.ok}
    >
      <ActionForm action={formAction} state={state} className="flex flex-col gap-3">
        <input type="hidden" name="id" value={project.id} />
        <FormAlert state={state} />
        <Field
          name="budget_amount"
          label={t("projects.budget.planned")}
          type="number"
          min="0"
          step="0.01"
          defaultValue={project.budget_amount ?? "0"}
          error={fieldError(state, "budget_amount")}
        />
        <Field
          name="currency"
          label={t("projects.field.currency")}
          maxLength={3}
          defaultValue={project.currency}
          error={fieldError(state, "currency")}
        />
        <button type="submit" className="btn-secondary" disabled={pending}>
          <Wallet className="size-4" aria-hidden /> {pending ? t("common.saving") : t("projects.budget.save")}
        </button>
      </ActionForm>
    </FormDialog>
  );
}

/** A09 — a real expense line. */
export function ExpenseForm({ project }: { project: ProjectRow }) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(recordExpense, {});
  if (!can(project, "record_expense")) return null;
  return (
    <FormDialog
      label={
        <>
          <Plus className="size-4" aria-hidden /> {t("projects.budget.add")}
        </>
      }
      tone="secondary"
      done={state.ok}
    >
      <ActionForm action={formAction} state={state} className="flex flex-col gap-3">
        <input type="hidden" name="id" value={project.id} />
        <FormAlert state={state} />
        <Field name="label" label={t("projects.budget.label")} required error={fieldError(state, "label")} />
        <div className="grid gap-3 sm:grid-cols-2">
          <Field
            name="amount"
            label={t("projects.budget.amount")}
            type="number"
            min="0.01"
            step="0.01"
            required
            error={fieldError(state, "amount")}
          />
          <Field
            name="incurred_on"
            label={t("projects.budget.date")}
            type="date"
            error={fieldError(state, "incurred_on")}
          />
        </div>
        <Field name="category" label={t("projects.budget.category")} error={fieldError(state, "category")} />
        <button type="submit" className="btn-secondary self-start" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {pending ? t("common.saving") : t("projects.budget.addAction")}
        </button>
      </ActionForm>
    </FormDialog>
  );
}

/** A03 — add a member. */
export function MemberForm({
  project,
  members,
  existing,
}: {
  project: ProjectRow;
  members: Member[];
  existing: number[];
}) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(addMember, {});
  if (!can(project, "add_member")) return null;
  const available = members.filter((m) => !existing.includes(m.id));
  if (available.length === 0) return null;
  return (
    <FormDialog
      label={
        <>
          <Plus className="size-4" aria-hidden /> {t("projects.members.add")}
        </>
      }
      tone="secondary"
      done={state.ok}
    >
      <ActionForm action={formAction} state={state} className="flex flex-col gap-3">
        <input type="hidden" name="id" value={project.id} />
        <FormAlert state={state} />
        <Select
          name="user_id"
          label={t("projects.members.user")}
          placeholder={t("projects.members.choose")}
          required
          options={available.map((m) => ({ value: m.id, label: m.name }))}
          error={fieldError(state, "user_id")}
        />
        <Select
          name="role"
          label={t("projects.members.role")}
          defaultValue="member"
          options={[
            { value: "member", label: t("projects.role.member") },
            { value: "observer", label: t("projects.role.observer") },
          ]}
          error={fieldError(state, "role")}
        />
        <button type="submit" className="btn-secondary self-start" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {pending ? t("common.saving") : t("projects.members.addAction")}
        </button>
      </ActionForm>
    </FormDialog>
  );
}

/** A05 — add a milestone at the end of the list. */
export function MilestoneForm({ project }: { project: ProjectRow }) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(createMilestone, {});
  if (!can(project, "add_milestone")) return null;
  return (
    <FormDialog
      label={
        <>
          <Plus className="size-4" aria-hidden /> {t("projects.milestones.addAction")}
        </>
      }
      tone="secondary"
      done={state.ok}
    >
      <ActionForm action={formAction} state={state} className="flex flex-col gap-3">
        <input type="hidden" name="id" value={project.id} />
        <FormAlert state={state} />
        <Field
          name="name"
          label={t("projects.milestones.name")}
          required
          className="min-w-48 flex-1"
          error={fieldError(state, "name")}
        />
        <Field
          name="due_date"
          label={t("projects.milestones.due")}
          type="date"
          required
          error={fieldError(state, "due_date")}
        />
        <button type="submit" className="btn-secondary" disabled={pending}>
          <Plus className="size-4" aria-hidden /> {pending ? t("common.saving") : t("projects.milestones.addAction")}
        </button>
      </ActionForm>
    </FormDialog>
  );
}

/** A06 — quick add (title, due date): one line, Enter to add; the rest has defaults (Tesler's law). */
export function QuickTaskForm({ project }: { project: ProjectRow }) {
  const { t } = useT();
  const ref = useRef<HTMLDivElement>(null);
  const [state, formAction, pending] = useActionState<FormState, FormData>(createProjectTask, {});
  useEffect(() => {
    if (state.ok) {
      ref.current?.querySelector("form")?.reset();
      ref.current?.querySelector<HTMLInputElement>("input[name=title]")?.focus();
    }
  }, [state]);
  if (!can(project, "change")) return null;
  return (
    <div ref={ref}>
      <ActionForm action={formAction} state={state} className="flex flex-col gap-1 border-b border-line p-3">
        <input type="hidden" name="id" value={project.id} />
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="quick-title" className="sr-only">
            {t("projects.tasks.titleLabel")}
          </label>
          <input
            id="quick-title"
            name="title"
            required
            placeholder={t("projects.tasks.quickPlaceholder")}
            className="input h-10 min-w-48 flex-1"
          />
          <label htmlFor="quick-due" className="sr-only">
            {t("projects.tasks.due")}
          </label>
          <input id="quick-due" name="due_on" type="date" className="input h-10 w-40" />
          <button type="submit" className="btn-primary h-10" disabled={pending}>
            <Plus className="size-4" aria-hidden /> {t("projects.tasks.quickAdd")}
          </button>
        </div>
        {(state.error || state.fields) && (
          <p role="alert" className="text-sm text-danger-text">
            {Object.values(state.fields ?? {})[0]?.[0] ?? state.error}
          </p>
        )}
      </ActionForm>
    </div>
  );
}

/** A06 — full creation (all fields) and linking of an existing task, each in a dialog on demand. */
export function TaskForm({
  project,
  members,
  units,
  milestones,
  availableTasks,
}: {
  project: ProjectRow;
  members: Member[];
  units: UnitRow[];
  milestones: ProjectMilestoneRow[];
  availableTasks: TaskRow[];
}) {
  const { t } = useT();
  const [state, formAction, pending] = useActionState<FormState, FormData>(createProjectTask, {});
  const [linkState, linkAction, linkPending] = useActionState<FormState, FormData>(linkTask, {});
  if (!can(project, "change")) return null;
  const milestoneOptions = milestones.map((m) => ({ value: m.id, label: m.name }));
  return (
    <div className="flex flex-wrap gap-2">
      <FormDialog
        label={
          <>
            <SlidersHorizontal className="size-4" aria-hidden /> {t("projects.tasks.moreOptions")}
          </>
        }
        tone="secondary"
        done={state.ok}
      >
        <ActionForm action={formAction} state={state} className="flex flex-col gap-3">
          <input type="hidden" name="id" value={project.id} />
          <FormAlert state={state} />
          <Field name="title" label={t("projects.tasks.titleLabel")} required error={fieldError(state, "title")} />
          <TextArea
            name="description"
            label={t("projects.tasks.description")}
            error={fieldError(state, "description")}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Field name="due_on" label={t("projects.tasks.due")} type="date" error={fieldError(state, "due_on")} />
            <Select
              picker
              name="assignee_id"
              label={t("projects.tasks.assignee")}
              placeholder={t("projects.tasks.nobody")}
              options={members.map((m) => ({ value: m.id, label: m.name }))}
              error={fieldError(state, "assignee_id")}
            />
            <Select
              name="unit_id"
              label={t("projects.tasks.unit")}
              placeholder={t("projects.tasks.noUnit")}
              options={units.map((u) => ({ value: u.id, label: u.name }))}
              error={fieldError(state, "unit_id")}
            />
            <Select
              name="priority"
              label={t("projects.tasks.priority")}
              defaultValue="normal"
              options={[
                { value: "low", label: t("tasks.priority.low") },
                { value: "normal", label: t("tasks.priority.normal") },
                { value: "high", label: t("tasks.priority.high") },
              ]}
              error={fieldError(state, "priority")}
            />
            <Select
              name="milestone_id"
              label={t("projects.tasks.milestone")}
              placeholder={t("projects.tasks.noMilestone")}
              options={milestoneOptions}
              error={fieldError(state, "milestone_id")}
            />
          </div>
          <button type="submit" className="btn-primary self-start" disabled={pending}>
            <Plus className="size-4" aria-hidden /> {pending ? t("common.saving") : t("projects.tasks.addAction")}
          </button>
        </ActionForm>
      </FormDialog>

      {availableTasks.length > 0 && (
        <FormDialog
          label={
            <>
              <Link2 className="size-4" aria-hidden /> {t("projects.tasks.linkExisting")}
            </>
          }
          tone="secondary"
          done={linkState.ok}
        >
          <ActionForm action={linkAction} state={linkState} className="flex flex-col gap-3">
            <input type="hidden" name="id" value={project.id} />
            <FormAlert state={linkState} />
            <Select
              picker
              name="task_id"
              label={t("projects.tasks.existing")}
              placeholder={t("projects.tasks.choose")}
              required
              options={availableTasks.map((task) => ({ value: task.id, label: task.title }))}
              error={fieldError(linkState, "task_id")}
            />
            <Select
              name="milestone_id"
              label={t("projects.tasks.milestone")}
              placeholder={t("projects.tasks.noMilestone")}
              options={milestoneOptions}
              error={fieldError(linkState, "milestone_id")}
            />
            <button type="submit" className="btn-primary self-start" disabled={linkPending}>
              <Link2 className="size-4" aria-hidden />{" "}
              {linkPending ? t("common.saving") : t("projects.tasks.linkAction")}
            </button>
          </ActionForm>
        </FormDialog>
      )}
    </div>
  );
}

/** Remove a task from the project: 32 px target, named in the label, confirmation; the task itself is kept. */
export function UnlinkButton({
  projectId,
  linkId,
  title,
}: {
  projectId: string | number;
  linkId: string | number;
  title: string;
}) {
  const { t } = useT();
  return (
    <form
      action={unlinkTask}
      onSubmit={(e) => {
        if (!window.confirm(t("projects.tasks.unlinkConfirm", { title }))) e.preventDefault();
      }}
    >
      <input type="hidden" name="id" value={projectId} />
      <input type="hidden" name="link_id" value={linkId} />
      <button
        type="submit"
        className="grid size-8 place-items-center rounded-md text-muted hover:bg-danger-subtle hover:text-danger-text"
        aria-label={t("projects.tasks.unlinkNamed", { title })}
        title={t("projects.tasks.unlink")}
      >
        <X className="size-4" aria-hidden />
      </button>
    </form>
  );
}

export { TaskCheck } from "@/components/task-check";
