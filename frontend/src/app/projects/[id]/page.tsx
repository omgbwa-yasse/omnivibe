import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowDown, ArrowUp, CalendarClock, ListChecks, Pencil, TriangleAlert, Users, Wallet } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Project,
  Task,
  Unit,
  allRows,
  entityMembers,
  modulesFor,
  findRow,
  projectExpenses,
  projectHistory,
  projectMembers,
  projectMilestones,
  projectTasks,
  type HistoryRow,
  type Member,
  type ProjectBudgetEntryRow,
  type ProjectMemberRow,
  type ProjectMilestoneRow,
  type ProjectRow,
  type ProjectTaskLinkRow,
  type TaskRow,
  type UnitRow,
} from "@/lib/api";
import { MILESTONE_STATUS_TONE, TASK_STATUS_TONE, formatDate, formatDateTime } from "@/lib/labels";

import { markMilestone, moveMilestone, removeMember } from "../actions";
import {
  BudgetForm,
  ExpenseForm,
  MemberForm,
  MilestoneForm,
  QuickTaskForm,
  TaskForm,
  TaskCheck,
  TransitionPanel,
  UnlinkButton,
} from "./project-actions";
import { ConfirmButton } from "@/components/confirm-button";

/** A08 — project record: dashboard figures, milestones, tasks, budget, members and history. */
const TABS = ["overview", "tasks", "milestones", "budget", "history"] as const;
type Tab = (typeof TABS)[number];
const FILTERS = ["open", "late", "done", "all"] as const;
type TaskFilter = (typeof FILTERS)[number];

export default async function ProjectPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ tab?: string; f?: string }>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const tab: Tab = (TABS as readonly string[]).includes(sp.tab ?? "") ? (sp.tab as Tab) : "overview";
  const filter: TaskFilter = (FILTERS as readonly string[]).includes(sp.f ?? "") ? (sp.f as TaskFilter) : "open";
  const { t, intl, timeZone } = await getT();

  let project: ProjectRow | null;
  let milestones: ProjectMilestoneRow[] = [];
  let members: ProjectMemberRow[] = [];
  let links: ProjectTaskLinkRow[] = [];
  let history: HistoryRow[] = [];
  let expenses: ProjectBudgetEntryRow[] = [];
  let people: Member[] = [];
  let units: UnitRow[] = [];
  let availableTasks: TaskRow[] = [];

  try {
    project = await findRow<ProjectRow>(Project, id);
    if (project) {
      const canChange = project.allowed_actions?.includes("change") ?? false;
      const budgetVisible = project.budget_amount !== null;
      [milestones, members, links, history, people, units] = await Promise.all([
        projectMilestones(id).catch(() => []),
        projectMembers(id).catch(() => []),
        projectTasks(id).catch(() => []),
        projectHistory(id).catch(() => []),
        entityMembers(project.entity_id).catch(() => []),
        canChange
          ? allRows<UnitRow>(Unit.where("entity", "=", project.entity_id).orderBy("name", "asc")).catch(() => [])
          : Promise.resolve([]),
      ]);
      if (budgetVisible) expenses = await projectExpenses(id).catch(() => []);
      if (canChange) {
        const linked = new Set(links.map((l) => l.task_id));
        const tasks = await allRows<TaskRow>(
          Task.where("entity", "=", project.entity_id).where("state", "=", "all").orderBy("created_at", "asc"),
          200,
        ).catch(() => []);
        availableTasks = tasks.filter((task) => !linked.has(task.id));
      }
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!project) notFound();

  const flow: ProjectRow["status"][] =
    project.status === "cancelled"
      ? ["draft", "active", "cancelled"]
      : project.status === "on_hold"
        ? ["draft", "active", "on_hold"]
        : ["draft", "active", "closed"];
  const budgetVisible = project.budget_amount !== null;
  const planned = Number(project.budget_amount ?? 0);
  const spent = Number(project.spent ?? 0);
  const used = planned > 0 ? Math.min(100, Math.round((spent / planned) * 100)) : 0;
  const today = new Date().toISOString().slice(0, 10);
  const isOpen = (l: ProjectTaskLinkRow) => l.task_status === "todo" || l.task_status === "in_progress";
  const isLate = (l: ProjectTaskLinkRow) => isOpen(l) && !!l.task_due_on && l.task_due_on < today;
  const counts = {
    open: links.filter(isOpen).length,
    late: links.filter(isLate).length,
    done: links.filter((l) => !isOpen(l)).length,
    all: links.length,
  };
  const shown = links
    .filter((l) =>
      filter === "open" ? isOpen(l) : filter === "late" ? isLate(l) : filter === "done" ? !isOpen(l) : true,
    )
    .sort((a, b) => (a.task_due_on ?? "9999").localeCompare(b.task_due_on ?? "9999"));
  const tabHref = (t2: Tab, f?: TaskFilter) => `/projects/${project!.id}?tab=${t2}${f ? `&f=${f}` : ""}`;
  const tabCount: Partial<Record<Tab, number>> = { tasks: counts.open, milestones: milestones.length };

  const mods = await modulesFor(project.entity_id).catch(() => []);
  const on = (name: string) => mods.some((m) => m.name === name && m.enabled !== false);
  const gantt = on("projects_gantt");
  const timesheet = on("projects_timesheet_billing");
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("projects.title"), href: "/projects" }, { label: project.code }]}
        actions={
          <>
            {gantt && (
              <Link href={`/projects/${project.id}/gantt`} className="btn-secondary">
                Gantt
              </Link>
            )}
            {timesheet && (
              <Link href={`/projects/${project.id}/time`} className="btn-secondary">
                Temps passés
              </Link>
            )}
            {on("projects_raid") && (
              <Link href={`/projects/${project.id}/risks`} className="btn-secondary">
                Risques et problèmes
              </Link>
            )}
            {project.allowed_actions?.includes("change") && (
              <Link href={`/projects/${project.id}/edit`} className="btn-secondary">
                <Pencil className="size-4" aria-hidden /> {t("projects.edit.action")}
              </Link>
            )}
          </>
        }
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("projects.col.status")}
          current={project.status}
          steps={flow.map((v) => ({ value: v, label: t(`projects.status.${v}`) }))}
        />
      </div>

      <nav
        aria-label={t("projects.tabs.label")}
        className="flex gap-1 overflow-x-auto border-b border-line bg-surface px-4"
      >
        {TABS.map((k) => (
          <Link
            key={k}
            href={tabHref(k)}
            aria-current={tab === k ? "page" : undefined}
            className={`-mb-px border-b-2 px-3 py-2.5 text-sm font-medium whitespace-nowrap ${
              tab === k ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
            }`}
          >
            {t(`projects.tabs.${k}`)}
            {tabCount[k] ? (
              <span className="ms-1.5 rounded-full bg-gray-100 px-1.5 text-xs dark:bg-gray-800">{tabCount[k]}</span>
            ) : null}
          </Link>
        ))}
      </nav>

      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_300px]">
        <div className="flex min-w-0 flex-col gap-4">
          {tab === "overview" && (
            <article className="card p-6">
              <h1 className="mb-1 flex flex-wrap items-center gap-2 text-2xl font-medium">
                {project.name}
                {project.overrun && <Badge tone="danger">{t("projects.budget.overrun")}</Badge>}
              </h1>
              <p className="mb-4 font-mono text-sm text-muted">{project.code}</p>

              <dl className="grid gap-x-8 sm:grid-cols-2">
                <Row label={t("projects.col.manager")}>{project.manager_name ?? "—"}</Row>
                <Row label={t("projects.field.unit")}>
                  {project.carrying_unit_name ?? <span className="text-muted">{t("projects.field.noUnit")}</span>}
                </Row>
                <Row label={t("projects.field.start")}>{formatDate(project.start_date, intl)}</Row>
                <Row label={t("projects.field.end")}>{formatDate(project.end_date, intl)}</Row>
                <Row label={t("projects.col.progress")}>
                  <span className="flex items-center gap-2">
                    <span className="h-1.5 w-32 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                      <span className="block h-full bg-brand" style={{ width: `${project.progress}%` }} />
                    </span>
                    <span className="tabular-nums">{project.progress}%</span>
                  </span>
                </Row>
                <Row label={t("projects.col.tasks")}>
                  {t("projects.tasksSummary", { open: project.tasks_open, total: project.task_total })}
                </Row>
                <Row label={t("projects.col.milestones")}>
                  {t("projects.milestonesShort", {
                    reached: project.milestones_reached,
                    total: project.milestones_total,
                  })}
                </Row>
                <Row label={t("projects.createdBy")}>{project.created_by_name ?? "—"}</Row>
              </dl>

              {project.description && (
                <>
                  <h2 className="mt-6 mb-2 text-lg font-medium">{t("projects.field.description")}</h2>
                  <p className="whitespace-pre-line">{project.description}</p>
                </>
              )}
              {project.hold_reason && (
                <p className="mt-4 rounded-md bg-warning-subtle p-3 text-sm text-warning-text">
                  {t("projects.actions.holdReasonShown", { reason: project.hold_reason })}
                </p>
              )}
              {project.cancel_reason && (
                <p className="mt-4 rounded-md bg-danger-subtle p-3 text-sm text-danger-text">
                  {t("projects.actions.cancelReasonShown", { reason: project.cancel_reason })}
                </p>
              )}
            </article>
          )}

          {tab === "budget" && (
            <section className="card" aria-labelledby="budget">
              <h2 id="budget" className="flex items-center gap-2 border-b border-line px-4 py-3 text-lg font-medium">
                <Wallet className="size-5 text-muted" aria-hidden /> {t("projects.budget.title")}
              </h2>
              {budgetVisible ? (
                <>
                  <div className="grid gap-4 p-4 sm:grid-cols-3">
                    <Figure
                      label={t("projects.budget.planned")}
                      value={`${project.budget_amount} ${project.currency}`}
                    />
                    <Figure label={t("projects.budget.spent")} value={`${project.spent} ${project.currency}`} />
                    <Figure
                      label={t("projects.budget.remaining")}
                      value={`${project.remaining} ${project.currency}`}
                      danger={project.overrun ?? false}
                    />
                  </div>
                  <div className="px-4 pb-4">
                    <div className="h-2 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                      <div
                        className={`h-full ${project.overrun ? "bg-danger" : "bg-brand"}`}
                        style={{ width: `${used}%` }}
                      />
                    </div>
                    <p className="mt-1 text-xs text-muted">{t("projects.budget.used", { percent: used })}</p>
                  </div>
                  {expenses.length > 0 && (
                    <div className="overflow-x-auto border-t border-line">
                      <table className="w-full text-sm">
                        <thead className="border-b border-line text-left text-muted">
                          <tr>
                            <th className="px-4 py-2 font-medium">{t("projects.budget.date")}</th>
                            <th className="px-4 py-2 font-medium">{t("projects.budget.label")}</th>
                            <th className="px-4 py-2 font-medium">{t("projects.budget.category")}</th>
                            <th className="px-4 py-2 text-end font-medium">{t("projects.budget.amount")}</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-line">
                          {expenses.map((entry) => (
                            <tr key={entry.id}>
                              <td className="px-4 py-2 whitespace-nowrap">{formatDate(entry.incurred_on, intl)}</td>
                              <td className="px-4 py-2">{entry.label}</td>
                              <td className="px-4 py-2 text-muted">{entry.category || "—"}</td>
                              <td className="px-4 py-2 text-end tabular-nums">
                                {entry.amount} {project.currency}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                  <div className="flex flex-wrap gap-2 p-4">
                    <ExpenseForm project={project} />
                    <BudgetForm project={project} />
                  </div>
                </>
              ) : (
                <p className="p-4 text-sm text-muted">{t("projects.budget.hiddenHelp")}</p>
              )}
            </section>
          )}

          {tab === "milestones" && (
            <section className="card" aria-labelledby="milestones">
              <h2
                id="milestones"
                className="flex items-center gap-2 border-b border-line px-4 py-3 text-lg font-medium"
              >
                <CalendarClock className="size-5 text-muted" aria-hidden />{" "}
                <span className="me-auto">{t("projects.milestones.title")}</span>
                <MilestoneForm project={project} />
              </h2>
              {milestones.length === 0 ? (
                <p className="p-4 text-sm text-muted">{t("projects.milestones.empty")}</p>
              ) : (
                <ol className="divide-y divide-line">
                  {milestones.map((milestone, index) => (
                    <li key={milestone.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                      <span className="w-6 text-end text-sm text-muted tabular-nums">{milestone.order}</span>
                      <span className="min-w-0 flex-1">
                        <span className="font-medium">{milestone.name}</span>
                        <span className="block text-xs text-muted">
                          {t("projects.milestones.dueOn", { date: formatDate(milestone.due_date, intl) })}
                        </span>
                      </span>
                      <Badge tone={MILESTONE_STATUS_TONE[milestone.status]}>
                        {t(`projects.milestoneStatus.${milestone.status}`)}
                      </Badge>
                      {milestone.late && (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-danger-text">
                          <TriangleAlert className="size-3.5" aria-hidden /> {t("projects.milestones.late")}
                        </span>
                      )}
                      {milestone.allowed_actions?.includes("mark_reached") && (
                        <form action={markMilestone}>
                          <input type="hidden" name="milestone_id" value={milestone.id} />
                          <input type="hidden" name="status" value="reached" />
                          <ConfirmButton className="btn-secondary px-2 py-1 text-xs">
                            {t("projects.milestones.markReached")}
                          </ConfirmButton>
                        </form>
                      )}
                      {milestone.allowed_actions?.includes("mark_missed") && (
                        <form action={markMilestone}>
                          <input type="hidden" name="milestone_id" value={milestone.id} />
                          <input type="hidden" name="status" value="missed" />
                          <ConfirmButton className="btn-secondary px-2 py-1 text-xs">
                            {t("projects.milestones.markMissed")}
                          </ConfirmButton>
                        </form>
                      )}
                      {project.allowed_actions?.includes("add_milestone") && (
                        <span className="flex gap-1">
                          <form action={moveMilestone}>
                            <input type="hidden" name="project_id" value={project.id} />
                            <input type="hidden" name="milestone_id" value={milestone.id} />
                            <input type="hidden" name="direction" value="up" />
                            <ConfirmButton
                              className="btn-secondary px-1.5 py-1"
                              aria-label={t("projects.milestones.moveUp")}
                              disabled={index === 0}
                            >
                              <ArrowUp className="size-3.5" aria-hidden />
                            </ConfirmButton>
                          </form>
                          <form action={moveMilestone}>
                            <input type="hidden" name="project_id" value={project.id} />
                            <input type="hidden" name="milestone_id" value={milestone.id} />
                            <input type="hidden" name="direction" value="down" />
                            <ConfirmButton
                              className="btn-secondary px-1.5 py-1"
                              aria-label={t("projects.milestones.moveDown")}
                              disabled={index === milestones.length - 1}
                            >
                              <ArrowDown className="size-3.5" aria-hidden />
                            </ConfirmButton>
                          </form>
                        </span>
                      )}
                    </li>
                  ))}
                </ol>
              )}
            </section>
          )}

          {tab === "tasks" && (
            <section className="card" aria-labelledby="tasks">
              <h2
                id="tasks"
                className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3 text-lg font-medium"
              >
                <ListChecks className="size-5 text-muted" aria-hidden />{" "}
                <span className="me-auto">{t("projects.tasks.title")}</span>
                <TaskForm
                  project={project}
                  members={people}
                  units={units}
                  milestones={milestones}
                  availableTasks={availableTasks}
                />
              </h2>
              <QuickTaskForm project={project} />
              <div
                role="group"
                aria-label={t("projects.tasks.filter")}
                className="flex flex-wrap gap-1 border-b border-line px-3 py-2"
              >
                {FILTERS.map((f) => (
                  <Link
                    key={f}
                    href={tabHref("tasks", f)}
                    aria-current={filter === f ? "true" : undefined}
                    className={`rounded-full px-3 py-1 text-sm ${
                      filter === f ? "bg-brand text-white" : "text-muted hover:bg-gray-100 dark:hover:bg-gray-800"
                    } ${f === "late" && counts.late ? "font-medium" : ""}`}
                  >
                    {t(`projects.tasks.filters.${f}`)} <span className="tabular-nums">({counts[f]})</span>
                  </Link>
                ))}
              </div>
              {shown.length === 0 ? (
                <p className="p-6 text-center text-sm text-muted">
                  {links.length === 0 ? t("projects.tasks.empty") : t("projects.tasks.noneInFilter")}
                </p>
              ) : (
                <ul className="divide-y divide-line">
                  {shown.map((link) => (
                    <li key={link.id} className="flex flex-wrap items-center gap-3 px-4 py-3 text-sm">
                      <TaskCheck taskId={link.task_id} status={link.task_status} title={link.task_title} />
                      <Link
                        href={`/tasks/${link.task_id}`}
                        className={`min-w-0 flex-1 font-medium hover:underline ${link.task_status === "done" ? "text-muted line-through" : "text-brand"}`}
                      >
                        {link.task_title}
                      </Link>
                      {link.milestone_name && <span className="text-xs text-muted">{link.milestone_name}</span>}
                      <span className="text-xs text-muted">{link.task_assignee_name ?? ""}</span>
                      <span className={`text-xs ${isLate(link) ? "font-medium text-danger-text" : "text-muted"}`}>
                        {formatDate(link.task_due_on, intl)}
                      </span>
                      <Badge tone={TASK_STATUS_TONE[link.task_status]}>{t(`tasks.status.${link.task_status}`)}</Badge>
                      {project.allowed_actions?.includes("change") && (
                        <UnlinkButton projectId={project.id} linkId={link.id} title={link.task_title} />
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {tab === "history" && (
            <section className="card p-6" aria-labelledby="project-history">
              <h2 id="project-history" className="mb-3 text-lg font-medium">
                {t("projects.history.title")}
              </h2>
              {history.length === 0 ? (
                <p className="text-muted">{t("projects.history.empty")}</p>
              ) : (
                <ol className="relative ms-2 border-s border-line">
                  {history.map((entry, index) => (
                    <li key={index} className="ms-4 pb-4 last:pb-0">
                      <span
                        className="absolute -start-1.5 mt-1.5 size-3 rounded-full border-2 border-surface bg-brand"
                        aria-hidden
                      />
                      <p className="text-sm font-medium">
                        {t(`projects.history.${entry.action}`, { defaultValue: entry.action })}
                      </p>
                      <p className="text-xs text-muted">
                        {formatDateTime(entry.at, intl, timeZone)} ·{" "}
                        {t("mail.history.by", { name: entry.actor ?? t("projects.history.system") })}
                      </p>
                    </li>
                  ))}
                </ol>
              )}
            </section>
          )}
        </div>

        <aside className="flex flex-col gap-4">
          <TransitionPanel project={project} />

          <section className="card p-4" aria-labelledby="members">
            <h2 id="members" className="mb-3 flex items-center gap-2 font-medium">
              <Users className="size-4 text-muted" aria-hidden /> {t("projects.members.title")}
            </h2>
            {members.length === 0 ? (
              <p className="text-sm text-muted">{t("projects.members.empty")}</p>
            ) : (
              <ul className="divide-y divide-line text-sm">
                {members.map((member) => (
                  <li key={member.user_id} className="flex items-center gap-2 py-2">
                    <span className="min-w-0 flex-1 truncate">{member.name ?? "—"}</span>
                    <Badge tone={member.role === "manager" ? "brand" : "neutral"}>
                      {t(`projects.role.${member.role}`)}
                    </Badge>
                    {member.role !== "manager" && project.allowed_actions?.includes("add_member") && (
                      <form action={removeMember}>
                        <input type="hidden" name="id" value={project.id} />
                        <input type="hidden" name="user_id" value={member.user_id} />
                        <ConfirmButton className="text-xs text-muted hover:text-danger-text hover:underline">
                          {t("projects.members.remove")}
                        </ConfirmButton>
                      </form>
                    )}
                  </li>
                ))}
              </ul>
            )}
            <div className="mt-3">
              <MemberForm project={project} members={people} existing={members.map((m) => m.user_id)} />
            </div>
          </section>
        </aside>
      </div>
    </>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline gap-3 border-b border-line py-2">
      <dt className="w-36 shrink-0 text-sm text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

function Figure({ label, value, danger = false }: { label: string; value: string; danger?: boolean }) {
  return (
    <div className="rounded-lg border border-line p-3">
      <p className="text-xs text-muted">{label}</p>
      <p className={`text-lg font-medium tabular-nums ${danger ? "text-danger-text" : ""}`}>{value}</p>
    </div>
  );
}
