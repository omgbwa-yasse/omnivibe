import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Tâches récurrentes" };

type Rule = {
  id: number;
  title: string;
  frequency: string;
  frequency_label: string;
  interval: number;
  next_on: string;
  active: boolean;
  created: number;
  assignee: string;
  priority: string;
};
const EVERY: Record<string, string> = { daily: "jours", weekly: "semaines", monthly: "mois" };

/** Add-on tasks_recurring: rules that create a task at each due date. */
export default async function RecurringTasksPage() {
  let d: { items: Rule[]; can_manage: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    d = await request("GET", `/tasks_recurring/rules?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/tasks/recurring";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Tâches", href: "/tasks" }, { label: "Récurrentes" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Tâches récurrentes</h1>
          {d.can_manage && d.items.length > 0 && (
            <span className="ml-auto">
              <AddonButton
                path="/tasks_recurring/run"
                page={page}
                label="Générer les tâches dues"
                fields={{ entity: eid }}
                ok="Tâches générées."
              />
            </span>
          )}
        </div>
        {d.can_manage && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Nouvelle règle</h2>
            <AddonButton
              path="/tasks_recurring/rules"
              page={page}
              label="Créer"
              fields={{ entity: eid }}
              ok="Règle créée."
              primary
            >
              <label className="flex flex-1 flex-col text-xs text-muted">
                Titre
                <input name="title" required className="input text-sm text-fg" placeholder="Relevé des compteurs" />
              </label>
              <label className="flex flex-col text-xs text-muted">
                Tous les
                <input name="interval" defaultValue="1" inputMode="numeric" className="input w-16 text-sm text-fg" />
              </label>
              <label className="flex flex-col text-xs text-muted">
                Fréquence
                <select name="frequency" defaultValue="weekly" className="input w-auto text-sm text-fg">
                  <option value="daily">jours</option>
                  <option value="weekly">semaines</option>
                  <option value="monthly">mois</option>
                </select>
              </label>
              <label className="flex flex-col text-xs text-muted">
                Première échéance
                <input name="next_on" type="date" className="input w-auto text-sm text-fg" />
              </label>
            </AddonButton>
          </section>
        )}
        {d.items.length === 0 && <p className="text-muted">Aucune règle.</p>}
        <ul className="flex flex-col gap-1">
          {d.items.map((r) => (
            <li
              key={r.id}
              className={`card flex flex-wrap items-baseline gap-x-3 p-3 text-sm ${r.active ? "" : "opacity-60"}`}
            >
              <span className="min-w-48 flex-1">
                <span className="font-medium">{r.title}</span>
                <span className="block text-xs text-muted">
                  {r.interval === 1 ? r.frequency_label : `Tous les ${r.interval} ${EVERY[r.frequency]}`}
                  {r.assignee && ` · ${r.assignee}`} · {r.created} créée(s)
                </span>
              </span>
              <span className="text-muted">{r.active ? `Prochaine : ${formatDate(r.next_on, "fr")}` : "En pause"}</span>
              {d.can_manage && (
                <AddonButton
                  path={`/tasks_recurring/rules/${r.id}/toggle`}
                  page={page}
                  label={r.active ? "Mettre en pause" : "Reprendre"}
                />
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
