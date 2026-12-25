import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { Picker } from "@/components/picker";

export const metadata: Metadata = { title: "Gantt du projet" };

type Task = {
  id: number;
  title: string;
  status: string;
  assignee: string;
  start_on: string;
  end_on: string;
  progress: number;
  critical: boolean;
};
type Dep = { id: number; predecessor: number; successor: number; lag_days: number };
type Chart = {
  project: {
    id: string;
    name: string;
    code: string;
    start_date: string;
    end_date: string;
    planned_end: string | null;
    late: boolean;
  };
  tasks: Task[];
  dependencies: Dep[];
  milestones: { name: string; due_date: string; status: string }[];
  can_change: boolean;
};

const DAY = 86_400_000;
const t0 = (d: string) => new Date(`${d}T00:00:00`).getTime();
const short = (d: string) =>
  new Date(`${d}T00:00:00`).toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit" });

/** Add-on projects_gantt: bars on a time axis, finish-to-start dependencies, critical path in red. */
export default async function GanttPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let data: Chart;
  try {
    data = await request<Chart>("GET", `/projects_gantt/projects/${encodeURIComponent(id)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/projects/${id}/gantt`;
  const { project, tasks } = data;
  const dates = [project.start_date, project.end_date, ...tasks.flatMap((x) => [x.start_on, x.end_on])];
  const from = Math.min(...dates.map(t0));
  const to = Math.max(...dates.map(t0)) + DAY;
  const pct = (d: string) => ((t0(d) - from) / (to - from)) * 100;
  const width = (a: string, b: string) => Math.max(((t0(b) + DAY - t0(a)) / (to - from)) * 100, 0.8);
  const title = new Map(tasks.map((x) => [x.id, x.title]));
  const today = new Date().toISOString().slice(0, 10);
  const months: { label: string; left: number }[] = [];
  for (let d = new Date(from); d.getTime() < to; d = new Date(d.getFullYear(), d.getMonth() + 1, 1)) {
    const first = new Date(d.getFullYear(), d.getMonth(), 1).getTime();
    months.push({
      label: d.toLocaleDateString("fr-FR", { month: "short", year: "2-digit" }),
      left: ((Math.max(first, from) - from) / (to - from)) * 100,
    });
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Projets", href: "/projects" },
          { label: project.code, href: `/projects/${id}` },
          { label: "Gantt" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-baseline gap-2">
          <h1 className="text-xl font-semibold">{project.name}</h1>
          <span className={`text-sm ${project.late ? "text-danger" : "text-muted"}`}>
            Fin prévue {project.planned_end ? short(project.planned_end) : "—"} · échéance {short(project.end_date)}
          </span>
        </div>
        {tasks.length === 0 ? (
          <p className="text-muted">Aucune tâche dans ce projet.</p>
        ) : (
          <section className="card overflow-x-auto p-3" aria-label="Diagramme de Gantt">
            <div className="min-w-[640px]">
              <div className="relative ml-[38%] h-6 border-b border-line text-xs text-muted">
                {months.map((m) => (
                  <span key={m.label} className="absolute top-1" style={{ left: `${m.left}%` }}>
                    {m.label}
                  </span>
                ))}
              </div>
              <ul>
                {tasks.map((x) => (
                  <li key={x.id} className="flex items-center border-b border-line/60 py-1.5 text-sm">
                    <span className="w-[38%] truncate pr-2" title={x.title}>
                      {x.title}
                      {x.assignee && <span className="text-xs text-muted"> · {x.assignee}</span>}
                    </span>
                    <span className="relative h-5 flex-1">
                      {today >= project.start_date && t0(today) <= to && (
                        <span
                          className="absolute inset-y-0 w-px bg-warning"
                          style={{ left: `${pct(today)}%` }}
                          aria-hidden
                        />
                      )}
                      <span
                        className={`absolute inset-y-0.5 overflow-hidden rounded ${x.critical ? "bg-danger/25 ring-1 ring-danger" : "bg-brand/20 ring-1 ring-brand/40"}`}
                        style={{ left: `${pct(x.start_on)}%`, width: `${width(x.start_on, x.end_on)}%` }}
                        title={`${short(x.start_on)} → ${short(x.end_on)}${x.critical ? " · chemin critique" : ""}`}
                      >
                        <span
                          className={`block h-full ${x.critical ? "bg-danger/50" : "bg-brand/50"}`}
                          style={{ width: `${x.progress}%` }}
                        />
                      </span>
                    </span>
                  </li>
                ))}
              </ul>
              {data.milestones.length > 0 && (
                <div className="relative ml-[38%] mt-2 h-5 text-xs">
                  {data.milestones.map((m) => (
                    <span
                      key={m.name}
                      className="absolute -translate-x-1/2"
                      style={{ left: `${pct(m.due_date)}%` }}
                      title={m.name}
                    >
                      ◆
                    </span>
                  ))}
                </div>
              )}
            </div>
            <p className="mt-2 text-xs text-muted">
              <span className="text-danger">■</span> chemin critique · <span className="text-warning">│</span>{" "}
              aujourd&apos;hui · ◆ jalon
            </p>
          </section>
        )}
        {data.can_change && tasks.length > 0 && (
          <>
            <section className="card flex flex-col gap-2 p-4">
              <h2 className="font-semibold">Dates des tâches</h2>
              {tasks.map((x) => (
                <details key={x.id} className="border-t border-line pt-2">
                  <summary className="cursor-pointer text-sm">
                    {x.title}{" "}
                    <span className="text-muted">
                      · {short(x.start_on)} → {short(x.end_on)} · {x.progress} %
                    </span>
                  </summary>
                  <div className="pt-2">
                    <AddonButton
                      path={`/projects_gantt/links/${x.id}/schedule`}
                      page={page}
                      label="Enregistrer"
                      ok="Planning mis à jour."
                    >
                      <label className="flex flex-col text-xs">
                        Début
                        <input type="date" name="start_on" defaultValue={x.start_on} className="input" required />
                      </label>
                      <label className="flex flex-col text-xs">
                        Fin
                        <input type="date" name="end_on" defaultValue={x.end_on} className="input" required />
                      </label>
                      <label className="flex flex-col text-xs">
                        Avancement %
                        <input
                          type="number"
                          name="progress"
                          min={0}
                          max={100}
                          defaultValue={x.progress}
                          className="input w-24"
                        />
                      </label>
                    </AddonButton>
                  </div>
                </details>
              ))}
            </section>
            <section className="card flex flex-col gap-2 p-4">
              <h2 className="font-semibold">Dépendances</h2>
              {data.dependencies.map((d) => (
                <div key={d.id} className="flex flex-wrap items-center gap-2 border-t border-line pt-2 text-sm">
                  <span>
                    {title.get(d.predecessor)} → {title.get(d.successor)}
                    {d.lag_days ? <span className="text-muted"> (+{d.lag_days} j)</span> : null}
                  </span>
                  <div className="ml-auto">
                    <AddonButton path={`/projects_gantt/dependencies/${d.id}/delete`} page={page} label="Retirer" />
                  </div>
                </div>
              ))}
              <AddonButton path="/projects_gantt/dependencies" page={page} label="Ajouter" ok="Dépendance ajoutée.">
                <label className="flex flex-col text-xs">
                  Après la fin de
                  <Picker
                    name="predecessor"
                    options={tasks.map((x) => ({ value: x.id, label: x.title }))}
                    className="w-auto"
                  />
                </label>
                <label className="flex flex-col text-xs">
                  commence
                  <Picker
                    name="successor"
                    options={tasks.map((x) => ({ value: x.id, label: x.title }))}
                    className="w-auto"
                  />
                </label>
                <label className="flex flex-col text-xs">
                  Décalage (j)
                  <input type="number" name="lag_days" defaultValue={0} className="input w-20" />
                </label>
              </AddonButton>
            </section>
          </>
        )}
      </div>
    </>
  );
}
