import Link from "next/link";
import { notFound } from "next/navigation";
import { CornerDownRight, Mail as MailIcon, Pencil, TriangleAlert } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, StatusBar } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Task,
  Unit,
  allRows,
  entityMembers,
  findRow,
  taskHistory,
  type HistoryRow,
  type Member,
  type TaskRow,
  type UnitRow,
} from "@/lib/api";
import { TASK_PRIORITY_TONE, TASK_STATUS_TONE, formatDate, formatDateTime } from "@/lib/labels";

import { TaskActionPanel } from "./action-panel";

/** Link to the object of another module the task is about (only known types get a link). */
const SOURCE_ROUTES: Record<string, (id: string) => string> = {
  "correspondence.mail": (id) => `/mail/${id}`,
};

/** A10 — Task record: details, subtasks, origin, history, and the actions the API allows. */
export default async function TaskPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl, timeZone } = await getT();

  let task: TaskRow | null;
  let subtasks: TaskRow[] = [];
  let history: HistoryRow[] = [];
  let members: Member[] = [];
  let units: UnitRow[] = [];
  try {
    task = await findRow<TaskRow>(Task, id);
    if (task) {
      const canAssign = task.allowed_actions?.includes("assign");
      [subtasks, history, members, units] = await Promise.all([
        allRows<TaskRow>(Task.where("parent_id", "=", task.id).where("state", "=", "all").orderBy("created_at", "asc")),
        taskHistory(task.id),
        canAssign ? entityMembers(task.entity_id) : Promise.resolve([]),
        canAssign
          ? allRows<UnitRow>(Unit.where("entity", "=", task.entity_id).orderBy("name", "asc"))
          : Promise.resolve([]),
      ]);
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  if (!task) notFound();

  const sourceHref = SOURCE_ROUTES[task.source_type]?.(task.source_id);

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("tasks.title"), href: "/tasks" },
          ...(task.parent_id ? [{ label: task.parent_title ?? "…", href: `/tasks/${task.parent_id}` }] : []),
          { label: task.title },
        ]}
        actions={
          task.allowed_actions?.includes("update") && (
            <Link href={`/tasks/${task.id}/edit`} className="btn-secondary">
              <Pencil className="size-4" aria-hidden /> {t("tasks.edit.action")}
            </Link>
          )
        }
      />
      <div className="overflow-x-auto border-b border-line bg-surface px-4 py-2">
        <StatusBar
          label={t("tasks.col.status")}
          current={task.status}
          steps={(task.status === "cancelled"
            ? (["todo", "cancelled"] as const)
            : (["todo", "in_progress", "done"] as const)
          ).map((v) => ({ value: v, label: t(`tasks.status.${v}`) }))}
        />
      </div>

      <div className="grid gap-4 p-4 lg:grid-cols-[1fr_320px]">
        <div className="flex flex-col gap-4">
          <article className="card p-6">
            <h1 className="mb-4 flex flex-wrap items-center gap-2 text-2xl font-medium">
              {task.title}
              <Badge tone={TASK_PRIORITY_TONE[task.priority]}>{t(`tasks.priority.${task.priority}`)}</Badge>
            </h1>
            <dl className="grid gap-x-8 sm:grid-cols-2">
              <Row label={t("tasks.col.assignee")}>
                {task.assignee_name ?? <span className="text-muted">{t("tasks.unassigned")}</span>}
                {task.unit_name && <span className="text-muted"> · {task.unit_name}</span>}
              </Row>
              <Row label={t("tasks.col.due")}>
                {task.overdue ? (
                  <span className="inline-flex items-center gap-1 font-medium text-danger-text dark:text-red-300">
                    <TriangleAlert className="size-4" aria-hidden /> {formatDate(task.due_on, intl)} (
                    {t("tasks.overdue")})
                  </span>
                ) : (
                  formatDate(task.due_on, intl)
                )}
              </Row>
              <Row label={t("tasks.createdBy")}>{task.created_by_name ?? t("tasks.history.system")}</Row>
              {task.source_type && (
                <Row label={t("tasks.origin")}>
                  {sourceHref ? (
                    <Link
                      href={sourceHref}
                      className="inline-flex items-center gap-1 font-mono text-brand hover:underline"
                    >
                      <MailIcon className="size-4" aria-hidden /> {task.source_label}
                    </Link>
                  ) : (
                    task.source_label
                  )}
                </Row>
              )}
              {task.parent_id && (
                <Row label={t("tasks.parent")}>
                  <Link href={`/tasks/${task.parent_id}`} className="text-brand hover:underline">
                    {task.parent_title}
                  </Link>
                </Row>
              )}
              {task.completed_at && (
                <Row label={t("tasks.completedAt")}>{formatDateTime(task.completed_at, intl, timeZone)}</Row>
              )}
              {task.cancel_reason && <Row label={t("tasks.cancelReason")}>{task.cancel_reason}</Row>}
            </dl>
            {task.description && (
              <>
                <h2 className="mt-6 mb-2 text-lg font-medium">{t("tasks.description")}</h2>
                <p className="whitespace-pre-line">{task.description}</p>
              </>
            )}
            {subtasks.length > 0 && (
              <>
                <h2 className="mt-6 mb-2 text-lg font-medium">{t("tasks.subtasks")}</h2>
                <ul className="divide-y divide-line rounded-md border border-line">
                  {subtasks.map((s) => (
                    <li key={s.id} className="flex flex-wrap items-center gap-3 px-3 py-2 text-sm">
                      <CornerDownRight className="size-4 text-muted" aria-hidden />
                      <Link href={`/tasks/${s.id}`} className="min-w-0 flex-1 text-brand hover:underline">
                        {s.title}
                      </Link>
                      <span className="text-muted">{s.assignee_name ?? s.unit_name ?? ""}</span>
                      <Badge tone={TASK_STATUS_TONE[s.status]}>{t(`tasks.status.${s.status}`)}</Badge>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </article>

          <section className="card p-6" aria-labelledby="history">
            <h2 id="history" className="mb-3 text-lg font-medium">
              {t("tasks.history.title")}
            </h2>
            {history.length === 0 ? (
              <p className="text-muted">{t("tasks.history.empty")}</p>
            ) : (
              <ol className="relative ms-2 border-s border-line">
                {history.map((h, i) => (
                  <li key={i} className="ms-4 pb-4 last:pb-0">
                    <span
                      className="absolute -start-1.5 mt-1.5 size-3 rounded-full border-2 border-surface bg-brand"
                      aria-hidden
                    />
                    <p className="text-sm font-medium">
                      {t(`tasks.history.${h.action}`, { defaultValue: h.action })}
                      {typeof h.details.assignee === "string" && (
                        <span className="font-normal text-muted"> · {h.details.assignee}</span>
                      )}
                      {typeof h.details.unit === "string" && (
                        <span className="font-normal text-muted"> · {h.details.unit}</span>
                      )}
                    </p>
                    <p className="text-xs text-muted">
                      {formatDateTime(h.at, intl, timeZone)} ·{" "}
                      {t("mail.history.by", { name: h.actor ?? t("tasks.history.system") })}
                    </p>
                    {typeof h.details.reason === "string" && <p className="mt-0.5 text-sm">« {h.details.reason} »</p>}
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>

        <aside className="card h-fit p-4">
          <h2 className="mb-3 font-medium">{t("tasks.actions.title")}</h2>
          <TaskActionPanel task={task} members={members} units={units} />
        </aside>
      </div>
    </>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-baseline gap-3 border-b border-line py-2">
      <dt className="w-32 shrink-0 text-sm text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
