import type { Metadata } from "next";
import Link from "next/link";

import { AddonLink } from "@/components/addon-link";
import { Plus, Search } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listProjects, type ProjectRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { PROJECT_STATUS_TONE, formatDate } from "@/lib/labels";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("projects.title") };
}

type Search = { q?: string; state?: "open" | "all" | "closed" | "cancelled"; page?: string };

const PER_PAGE = 20;

/** A08 — projects of the entity, with progress, milestones and budget (masked without `view_budget`). */
export default async function ProjectsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);
  const state = sp.state ?? "open";

  let rows: ProjectRow[] = [];
  let total = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const filters: Record<string, string | number | undefined> = {
      entity: entity.id,
      q: sp.q,
      ordering: "-created_at",
    };
    if (state === "open") filters.open = "true";
    else if (state === "closed") filters.status = "closed";
    else if (state === "cancelled") filters.status = "cancelled";
    const result = await listProjects(filters);
    total = result.total;
    rows = result.data.slice((page - 1) * PER_PAGE, page * PER_PAGE);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const pages = Math.max(1, Math.ceil(total / PER_PAGE));
  const href = (over: Partial<Search>) => {
    const q = new URLSearchParams();
    for (const [key, value] of Object.entries({ ...sp, ...over })) if (value) q.set(key, String(value));
    return `/projects?${q}`;
  };

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("projects.title") }]}
        actions={
          <>
            <AddonLink addon="projects_client_portal" href="/apps/projects_client_portal" label="Portail client" />
            {<>
            <AddonLink addon="projects_portfolio" href="/projects/portfolio" label="Portefeuille" />
            <AddonLink addon="projects_intake" href="/projects/requests" label="Demandes de projet" />
            <Link href="/projects/new" className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("projects.new")}
            </Link>
          </>}
          </>
        }
      >
        <form role="search" className="relative w-60">
          {state !== "open" && <input type="hidden" name="state" value={state} />}
          <label htmlFor="q" className="sr-only">
            {t("projects.searchPlaceholder")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder={t("projects.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        <Pager page={page} pages={pages} total={total} perPage={PER_PAGE} href={(p) => href({ page: String(p) })} />
      </ControlPanel>

      <div className="px-4 pt-4">
        <nav
          aria-label={t("projects.filters.label")}
          className="inline-flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {(
            [
              ["open", "projects.filters.open"],
              ["all", "projects.filters.all"],
              ["closed", "projects.filters.closed"],
              ["cancelled", "projects.filters.cancelled"],
            ] as const
          ).map(([value, label]) => (
            <Link
              key={value}
              href={href({ state: value, page: undefined })}
              aria-current={state === value ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm font-medium ${state === value ? "bg-brand text-white dark:text-gray-950" : "text-muted hover:text-fg"}`}
            >
              {t(label)}
            </Link>
          ))}
        </nav>
      </div>

      <div className="p-4">
        {rows.length === 0 ? (
          <div className="card">
            <EmptyState
              title={sp.q ? t("projects.emptySearch", { q: sp.q }) : t("projects.empty")}
              action={
                <Link href="/projects/new" className="btn-primary">
                  <Plus className="size-4" aria-hidden /> {t("projects.new")}
                </Link>
              }
            />
          </div>
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[900px] text-sm">
              <thead className="border-b border-line text-left text-muted">
                <tr>
                  <th className="px-4 py-2 font-medium">{t("projects.col.code")}</th>
                  <th className="px-4 py-2 font-medium">{t("projects.col.name")}</th>
                  <th className="px-4 py-2 font-medium">{t("projects.col.status")}</th>
                  <th className="px-4 py-2 font-medium">{t("projects.col.manager")}</th>
                  <th className="px-4 py-2 font-medium">{t("projects.col.dates")}</th>
                  <th className="px-4 py-2 font-medium">{t("projects.col.progress")}</th>
                  <th className="px-4 py-2 font-medium">{t("projects.col.budget")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {rows.map((project) => (
                  <tr key={project.id} className="hover:bg-gray-50 dark:hover:bg-gray-900/40">
                    <td className="px-4 py-3 font-mono whitespace-nowrap">
                      <Link href={`/projects/${project.id}`} className="text-brand hover:underline">
                        {project.code}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <Link href={`/projects/${project.id}`} className="font-medium hover:underline">
                        {project.name}
                      </Link>
                      {project.carrying_unit_name && (
                        <span className="block text-xs text-muted">{project.carrying_unit_name}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={PROJECT_STATUS_TONE[project.status]}>{t(`projects.status.${project.status}`)}</Badge>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">{project.manager_name ?? "—"}</td>
                    <td className="px-4 py-3 whitespace-nowrap text-muted">
                      {formatDate(project.start_date, intl)} → {formatDate(project.end_date, intl)}
                    </td>
                    <td className="px-4 py-3">
                      <span className="flex items-center gap-2">
                        <span className="h-1.5 w-24 overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                          <span className="block h-full bg-brand" style={{ width: `${project.progress}%` }} />
                        </span>
                        <span className="tabular-nums">{project.progress}%</span>
                      </span>
                      <span className="text-xs text-muted">
                        {t("projects.milestonesShort", {
                          reached: project.milestones_reached,
                          total: project.milestones_total,
                        })}
                      </span>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {project.budget_amount === null ? (
                        <span className="text-muted">{t("projects.budget.hidden")}</span>
                      ) : (
                        <span className="tabular-nums">
                          {project.spent} / {project.budget_amount} {project.currency}
                          {project.overrun && (
                            <span className="ms-2 inline-block align-middle">
                              <Badge tone="danger">{t("projects.budget.overrun")}</Badge>
                            </span>
                          )}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
