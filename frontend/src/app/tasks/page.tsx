import type { Metadata } from "next";
import Link from "next/link";
import { AddonLink } from "@/components/addon-link";
import { CheckCheck, CornerDownRight, Mail as MailIcon, Play, Plus, Search, TriangleAlert, User } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Task, allRows, modulesFor, paginate, type Page, type TaskRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { TASK_PRIORITY_TONE, TASK_STATUS_TONE, formatDate } from "@/lib/labels";

import { quickTransition } from "./actions";
import { TaskCheck } from "@/components/task-check";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("tasks.title") };
}

type Search = { scope?: "mine" | "unit" | "all"; view?: "board"; state?: "closed"; q?: string; page?: string };

/** A09 — My tasks / my unit / all, as a list or a board (list and dashboard templates). */
export default async function TasksPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const scope = sp.scope ?? "mine";
  const board = sp.view === "board";
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);

  let result: Page<TaskRow> | null = null;
  let boardRows: TaskRow[] = [];
  let recurring = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    recurring = (await modulesFor(entity.id).catch(() => [])).some(
      (m) => m.name === "tasks_recurring" && m.enabled !== false,
    );
    // Serialized by outlet-orm's "django" strategy: ?entity=1&scope=mine&state=open…
    let query = Task.where("entity", "=", entity.id).where("scope", "=", scope);
    if (sp.q) query = query.where("q", "=", sp.q);
    if (board) {
      boardRows = await allRows<TaskRow>(query.where("state", "=", "all").orderBy("due_on", "asc"), 200);
    } else {
      query = query.where("state", "=", sp.state ?? "open");
      result = await paginate<TaskRow>(query.orderBy("due_on", "asc"), page);
    }
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/tasks?${p}`;
  };
  const tab = (active: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${active ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("tasks.title") }]}
        actions={
          <>
            <AddonLink addon="tasks_kanban_dnd" href="/tasks/kanban" label="Kanban" /><AddonLink addon="tasks_time_tracking" href="/apps/tasks_time_tracking" label="Temps passés" />
            {<>
            {recurring && (
              <Link href="/tasks/recurring" className="btn-secondary">
                Récurrentes
              </Link>
            )}
            <Link href="/tasks/new" className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("tasks.new")}
            </Link>
          </>}
          </>
        }
      >
        <form role="search" className="relative w-60">
          {Object.entries(sp).map(([k, v]) =>
            k !== "q" && k !== "page" && v ? <input key={k} type="hidden" name={k} value={v} /> : null,
          )}
          <label htmlFor="q" className="sr-only">
            {t("tasks.searchPlaceholder")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder={t("tasks.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        {result && <Pager {...result} href={(p) => href({ page: String(p) })} />}
      </ControlPanel>

      <div className="flex flex-wrap items-center gap-2 px-4 pt-4">
        <nav aria-label={t("tasks.scope.label")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
          {(["mine", "unit", "all"] as const).map((s) => (
            <Link
              key={s}
              href={href({ scope: s, page: undefined })}
              aria-current={scope === s ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${scope === s ? "bg-brand text-white dark:text-gray-950" : "text-muted hover:text-fg"}`}
            >
              {t(`tasks.scope.${s}`)}
            </Link>
          ))}
        </nav>
        <nav aria-label={t("tasks.view.label")} className="flex gap-1 rounded-lg border border-line bg-surface p-0.5">
          <Link href={href({ view: undefined })} aria-current={!board ? "page" : undefined} className={tab(!board)}>
            {t("tasks.view.list")}
          </Link>
          <Link
            href={href({ view: "board", page: undefined })}
            aria-current={board ? "page" : undefined}
            className={tab(board)}
          >
            {t("tasks.view.board")}
          </Link>
        </nav>
        {!board && (
          <nav
            aria-label={t("tasks.state.label")}
            className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
          >
            {([undefined, "closed"] as const).map((st) => (
              <Link
                key={st ?? "open"}
                href={href({ state: st, page: undefined })}
                aria-current={sp.state === st ? "page" : undefined}
                className={tab(sp.state === st)}
              >
                {t(st ? "tasks.state.closed" : "tasks.state.open")}
              </Link>
            ))}
          </nav>
        )}
      </div>

      <div className="p-4">
        {board ? (
          <Board rows={boardRows} t={t} locale={intl} />
        ) : result && result.rows.length === 0 ? (
          <div className="card">
            <EmptyState
              title={scope === "mine" && !sp.q ? t("tasks.empty.mine") : t("tasks.empty.other")}
              action={
                <Link href="/tasks/new" className="btn-primary">
                  <Plus className="size-4" aria-hidden /> {t("tasks.new")}
                </Link>
              }
            />
          </div>
        ) : (
          <ul className="card divide-y divide-line">
            {result?.rows.map((task) => (
              <li key={task.id}>
                <TaskLine task={task} t={t} locale={intl} />
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}

type T = Awaited<ReturnType<typeof getT>>["t"];
type L = string; // BCP 47 tag of module 4

function Meta({ task, t, locale }: { task: TaskRow; t: T; locale: L }) {
  return (
    <span className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
      <span className="inline-flex items-center gap-1">
        <User className="size-3.5" aria-hidden /> {task.assignee_name ?? task.unit_name ?? t("tasks.unassigned")}
      </span>
      {task.due_on && (
        <span
          className={
            task.overdue ? "inline-flex items-center gap-1 font-medium text-danger-text dark:text-red-300" : ""
          }
        >
          {task.overdue && <TriangleAlert className="size-3.5" aria-hidden />}
          {formatDate(task.due_on, locale)}
          {task.overdue && <span className="sr-only"> ({t("tasks.overdue")})</span>}
        </span>
      )}
      {task.source_type === "correspondence.mail" && (
        <span className="inline-flex items-center gap-1 font-mono">
          <MailIcon className="size-3.5" aria-hidden /> {task.source_label}
        </span>
      )}
      {task.parent_title && (
        <span className="inline-flex items-center gap-1">
          <CornerDownRight className="size-3.5" aria-hidden /> {task.parent_title}
        </span>
      )}
      {task.subtasks_total > 0 && (
        <span>{t("tasks.subtasksCount", { open: task.subtasks_open, total: task.subtasks_total })}</span>
      )}
    </span>
  );
}

function TaskLine({ task, t, locale }: { task: TaskRow; t: T; locale: L }) {
  const canTick =
    task.allowed_actions?.includes("complete" as never) || task.allowed_actions?.includes("reopen" as never);
  return (
    <div className="flex items-start gap-3 px-4 py-3 hover:bg-gray-100 dark:hover:bg-gray-800">
      {canTick ? (
        <TaskCheck taskId={String(task.id)} status={task.status} title={task.title} />
      ) : (
        <span className="size-8 shrink-0" aria-hidden />
      )}
      <div className="min-w-0 flex-1">
        <Link href={`/tasks/${task.id}`} className="font-medium text-brand hover:underline">
          {task.title}
        </Link>
        <Meta task={task} t={t} locale={locale} />
      </div>
      <div className="flex shrink-0 items-center gap-2">
        {task.priority === "high" && <Badge tone="danger">{t("tasks.priority.high")}</Badge>}
        <Badge tone={TASK_STATUS_TONE[task.status]}>{t(`tasks.status.${task.status}`)}</Badge>
      </div>
    </div>
  );
}

/** Board: three columns; each card offers the steps the API allows (no drag and drop at MVP). */
function Board({ rows, t, locale }: { rows: TaskRow[]; t: T; locale: L }) {
  const columns = (["todo", "in_progress", "done"] as const).map((status) => ({
    status,
    rows: rows.filter((r) => r.status === status),
  }));
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {columns.map((col) => (
        <section
          key={col.status}
          aria-labelledby={`col-${col.status}`}
          className="rounded-lg bg-gray-100 p-3 dark:bg-gray-900"
        >
          <h2 id={`col-${col.status}`} className="mb-3 flex items-center justify-between text-sm font-medium">
            {t(`tasks.status.${col.status}`)}
            <span className="text-muted tabular-nums">{col.rows.length}</span>
          </h2>
          <ul className="flex flex-col gap-2">
            {col.rows.map((task) => (
              <li key={task.id} className="card p-3">
                <div className="flex items-start gap-2">
                  <Link href={`/tasks/${task.id}`} className="min-w-0 flex-1 font-medium text-brand hover:underline">
                    {task.title}
                  </Link>
                  <Badge tone={TASK_PRIORITY_TONE[task.priority]}>{t(`tasks.priority.${task.priority}`)}</Badge>
                </div>
                <Meta task={task} t={t} locale={locale} />
                {(task.allowed_actions?.includes("start") || task.allowed_actions?.includes("complete")) &&
                  col.status !== "done" && (
                    <form action={quickTransition} className="mt-2 flex gap-2">
                      <input type="hidden" name="id" value={task.id} />
                      {col.status === "todo" && task.allowed_actions?.includes("start") && (
                        <ConfirmButton name="action" value="start" className="btn-secondary h-8">
                          <Play className="size-3.5" aria-hidden /> {t("tasks.actions.start")}
                        </ConfirmButton>
                      )}
                      {task.allowed_actions?.includes("complete") && (
                        <ConfirmButton name="action" value="complete" className="btn-secondary h-8">
                          <CheckCheck className="size-3.5" aria-hidden /> {t("tasks.actions.complete")}
                        </ConfirmButton>
                      )}
                    </form>
                  )}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
