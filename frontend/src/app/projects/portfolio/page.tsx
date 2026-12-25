import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { savePortfolio } from "../pmo-actions";

type Health = {
  level: "green" | "amber" | "red";
  reasons: string[];
  progress: number;
  elapsed: number;
  spent: string;
  budget: string;
  budget_used: number;
  risks: { open: number; critical: number; issues: number } | null;
  next_milestone: { name: string; due_date: string } | null;
};
type Row = {
  id: string;
  code: string;
  name: string;
  status_label: string;
  manager: string;
  end_date: string;
  currency: string;
  health: Health;
};
type Portfolio = { id: number; kind: string; name: string; objective: string; project_ids: string[] };
type Data = {
  counts: Record<Health["level"], number>;
  total: number;
  budget: string;
  spent: string;
  projects: Row[];
  upcoming: { project: string; project_id: string; name: string; due_date: string }[];
  workload: { id: number; name: string; projects: number; open_tasks: number; overloaded: boolean }[];
  overload_limit: number;
  portfolios: { id: number; name: string; kind_label: string }[];
  portfolio: Portfolio | null;
  can_manage: boolean;
  all_projects: { id: string; label: string }[];
};

export const metadata: Metadata = { title: "Portefeuille de projets" };

const LEVEL = {
  green: { label: "Sain", dot: "bg-success", text: "text-success-text" },
  amber: { label: "À surveiller", dot: "bg-warning", text: "text-warning-text" },
  red: { label: "En difficulté", dot: "bg-danger", text: "text-danger-text" },
};

function PortfolioFields({ p, all, entityId }: { p?: Portfolio; all: Data["all_projects"]; entityId: number }) {
  return (
    <>
      <input type="hidden" name="entity" value={entityId} />
      {p && <input type="hidden" name="id" value={p.id} />}
      <Select
        name="kind"
        label="Type"
        options={[
          { value: "portfolio", label: "Portefeuille" },
          { value: "program", label: "Programme" },
        ]}
        defaultValue={p?.kind ?? "portfolio"}
      />
      <Field name="name" label="Nom" required defaultValue={p?.name} />
      <TextArea name="objective" label="Objectif stratégique servi" rows={2} defaultValue={p?.objective} />
      <fieldset className="max-h-56 overflow-y-auto rounded border border-line p-2 text-sm">
        <legend className="px-1 font-semibold">Projets</legend>
        {all.map((x) => (
          <label key={x.id} className="flex items-center gap-2 py-0.5 font-normal">
            <input type="checkbox" name="project_ids" value={x.id} defaultChecked={p?.project_ids.includes(x.id)} />
            {x.label}
          </label>
        ))}
      </fieldset>
    </>
  );
}

/** Add-on projects_portfolio — PMO dashboard: health of every project, upcoming milestones, workload. */
export default async function PortfolioPage({ searchParams }: { searchParams: Promise<{ p?: string }> }) {
  const sp = await searchParams;
  const { intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error="No entity" />;
  let d: Data;
  try {
    const q = sp.p ? `&portfolio=${encodeURIComponent(sp.p)}` : "";
    d = await request<Data>("GET", `/projects_portfolio/dashboard?entity=${entity.id}${q}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string, cur = "XAF") =>
    new Intl.NumberFormat(intl, { style: "currency", currency: cur, maximumFractionDigits: 0 }).format(Number(v));
  const chip = (active: boolean) =>
    `rounded-full border px-3 py-1 text-sm ${active ? "border-brand bg-brand-subtle font-medium text-brand" : "hover:border-brand"}`;
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Projets", href: "/projects" }, { label: "Portefeuille" }]}
        actions={
          d.can_manage && (
            <>
              {d.portfolio && (
                <SubmitForm action={savePortfolio} label="Modifier le portefeuille" tone="secondary">
                  <PortfolioFields p={d.portfolio} all={d.all_projects} entityId={entity.id} />
                </SubmitForm>
              )}
              <SubmitForm action={savePortfolio} label="Nouveau portefeuille">
                <PortfolioFields all={d.all_projects} entityId={entity.id} />
              </SubmitForm>
            </>
          )
        }
      />
      <div className="mx-auto max-w-[1300px] p-4">
        <nav aria-label="Portefeuilles" className="mb-4 flex flex-wrap gap-2">
          <Link href="/projects/portfolio" className={chip(!d.portfolio)}>
            Tous les projets en cours
          </Link>
          {d.portfolios.map((f) => (
            <Link key={f.id} href={`/projects/portfolio?p=${f.id}`} className={chip(d.portfolio?.id === f.id)}>
              {f.name} <span className="text-muted">· {f.kind_label}</span>
            </Link>
          ))}
        </nav>
        {d.portfolio?.objective && <p className="mb-4 text-sm">Objectif : {d.portfolio.objective}</p>}
        <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {(["green", "amber", "red"] as const).map((l) => (
            <div key={l} className="card p-3">
              <p className={`text-sm font-semibold ${LEVEL[l].text}`}>{LEVEL[l].label}</p>
              <p className="text-2xl font-semibold tabular-nums">{d.counts[l]}</p>
            </div>
          ))}
          <div className="card p-3">
            <p className="text-sm font-semibold">Budget</p>
            <p className="text-lg font-semibold tabular-nums">{money(d.budget)}</p>
          </div>
          <div className="card p-3">
            <p className="text-sm font-semibold">Dépensé</p>
            <p className="text-lg font-semibold tabular-nums">{money(d.spent)}</p>
          </div>
        </div>
        {d.projects.length === 0 ? (
          <EmptyState title="Aucun projet en cours dans ce portefeuille." />
        ) : (
          <div className="mb-6 overflow-x-auto rounded border border-line bg-surface">
            <table className="w-full text-sm">
              <thead className="bg-canvas">
                <tr>
                  <th className="p-2 text-start">Santé</th>
                  <th className="p-2 text-start">Projet</th>
                  <th className="p-2 text-start">Chef de projet</th>
                  <th className="p-2 text-start">Avancement</th>
                  <th className="p-2 text-start">Budget consommé</th>
                  <th className="p-2 text-start">Risques</th>
                  <th className="p-2 text-start">Prochain jalon</th>
                  <th className="p-2 text-start">Pourquoi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {d.projects.map((r) => (
                  <tr key={r.id}>
                    <td className="p-2">
                      <span className="flex items-center gap-2 whitespace-nowrap">
                        <span className={`size-3 rounded-full ${LEVEL[r.health.level].dot}`} aria-hidden />
                        {LEVEL[r.health.level].label}
                      </span>
                    </td>
                    <td className="p-2">
                      <Link href={`/projects/${r.id}`} className="font-medium text-brand hover:underline">
                        {r.code}
                      </Link>{" "}
                      {r.name}
                      <span className="block text-xs text-muted">
                        {r.status_label} · fin {r.end_date}
                      </span>
                    </td>
                    <td className="p-2">{r.manager}</td>
                    <td className="w-40 p-2">
                      <div className="h-2 rounded bg-canvas" aria-hidden>
                        <div className="h-2 rounded bg-brand" style={{ width: `${r.health.progress}%` }} />
                      </div>
                      <span className="text-xs text-muted">
                        {r.health.progress} % fait · {r.health.elapsed} % du temps
                      </span>
                    </td>
                    <td className="p-2 tabular-nums">
                      {Number(r.health.budget) ? `${r.health.budget_used} %` : "—"}
                      <span className="block text-xs text-muted">{money(r.health.spent, r.currency)}</span>
                    </td>
                    <td className="p-2">
                      {r.health.risks
                        ? `${r.health.risks.open} ouvert(s)${r.health.risks.critical ? `, ${r.health.risks.critical} critique(s)` : ""}`
                        : "—"}
                    </td>
                    <td className="p-2">
                      {r.health.next_milestone ? (
                        <>
                          {r.health.next_milestone.name}
                          <span className="block text-xs text-muted">{r.health.next_milestone.due_date}</span>
                        </>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="p-2 text-xs">{r.health.reasons.join(" · ") || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Jalons des 30 prochains jours</h2>
            {d.upcoming.length === 0 ? (
              <p className="text-sm text-muted">Aucun jalon à venir.</p>
            ) : (
              <ul className="divide-y divide-line text-sm">
                {d.upcoming.map((m, k) => (
                  <li key={k} className="flex gap-3 py-1.5">
                    <span className="w-24 tabular-nums text-muted">{m.due_date}</span>
                    <Link href={`/projects/${m.project_id}`} className="text-brand hover:underline">
                      {m.project}
                    </Link>
                    <span>{m.name}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Charge par personne</h2>
            <p className="mb-2 text-xs text-muted">
              Surcharge au-delà de {d.overload_limit} projets actifs en même temps.
            </p>
            {d.workload.length === 0 ? (
              <p className="text-sm text-muted">Aucun membre sur un projet actif.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr>
                    <th className="p-1 text-start">Personne</th>
                    <th className="p-1 text-end">Projets actifs</th>
                    <th className="p-1 text-end">Tâches ouvertes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {d.workload.map((w) => (
                    <tr key={w.id} className={w.overloaded ? "font-semibold text-danger-text" : ""}>
                      <td className="p-1">
                        {w.name}
                        {w.overloaded && " · surchargé"}
                      </td>
                      <td className="p-1 text-end tabular-nums">{w.projects}</td>
                      <td className="p-1 text-end tabular-nums">{w.open_tasks}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
