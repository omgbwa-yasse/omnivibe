import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { formatDate } from "@/lib/labels";
import { Picker } from "@/components/picker";

export const metadata: Metadata = { title: "Temps passés" };

type Entry = {
  id: number;
  date: string;
  user: string;
  task: string;
  hours: string;
  note: string;
  billable: boolean;
  rate: string | null;
  invoice: string;
};
type Data = {
  project: { id: string; code: string; name: string };
  customer: { id: string; name: string } | null;
  customers: { id: string; name: string }[];
  hourly_rate: string;
  default_rate: string;
  entries: Entry[];
  members: { id: number; name: string; rate: string }[];
  tasks: { id: number; title: string }[];
  to_invoice: { hours: string; amount: string } | null;
  can_manage: boolean;
  can_record: boolean;
};
const money = (v: string) => `${Number(v).toLocaleString("fr-FR")} XAF`;

/** Add-on projects_timesheet_billing: time spent on a project, invoiced to its client. */
export default async function TimePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let d: Data;
  try {
    d = await request<Data>("GET", `/projects_timesheet_billing/projects/${encodeURIComponent(id)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/projects/${d.project.id}/time`;
  const base = `/projects_timesheet_billing/projects/${d.project.id}`;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Projets", href: "/projects" },
          { label: d.project.code, href: `/projects/${d.project.id}` },
          { label: "Temps passés" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">{d.project.name} · temps passés</h1>
        {d.can_record && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Saisir du temps</h2>
            <AddonButton path={`${base}/entries`} page={page} label="Enregistrer" ok="Temps enregistré." primary>
              <label className="flex flex-col text-xs text-muted">
                Date
                <input name="date" type="date" className="input w-auto text-sm text-fg" />
              </label>
              <label className="flex flex-col text-xs text-muted">
                Heures
                <input name="hours" inputMode="decimal" required className="input w-20 text-sm text-fg" />
              </label>
              <label className="flex flex-col text-xs text-muted">
                Tâche
                <Picker
                  name="link"
                  options={d.tasks.map((t) => ({ value: t.id, label: t.title }))}
                  placeholder="—"
                  className="w-48 text-sm text-fg"
                />
              </label>
              <label className="flex flex-1 flex-col text-xs text-muted">
                Note
                <input name="note" className="input text-sm text-fg" />
              </label>
              <label className="flex items-center gap-1 self-end pb-2 text-sm">
                <input type="hidden" name="billable" value="false" />
                <input type="checkbox" name="billable" value="true" defaultChecked /> Facturable
              </label>
            </AddonButton>
          </section>
        )}
        {d.can_manage && (
          <section className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">Facturation</h2>
            <p className="text-sm">
              Client : <strong>{d.customer?.name ?? "non choisi"}</strong> · taux du projet :{" "}
              {d.hourly_rate ? money(d.hourly_rate) : `par défaut (${money(d.default_rate)})`} / h
            </p>
            <AddonButton path={`${base}/settings`} page={page} label="Enregistrer" ok="Réglages enregistrés.">
              <label className="flex flex-col text-xs text-muted">
                Client
                <Picker
                  name="customer"
                  options={d.customers.map((c) => ({ value: c.id, label: c.name }))}
                  placeholder="—"
                  className="w-56 text-sm text-fg"
                />
              </label>
              <label className="flex flex-col text-xs text-muted">
                Taux horaire du projet
                <input
                  name="hourly_rate"
                  inputMode="decimal"
                  defaultValue={d.hourly_rate}
                  className="input w-32 text-sm text-fg"
                />
              </label>
              {d.members.map((m) => (
                <label key={m.id} className="flex flex-col text-xs text-muted">
                  {m.name}
                  <input
                    name={`rate_${m.id}`}
                    inputMode="decimal"
                    placeholder={m.rate}
                    className="input w-28 text-sm text-fg"
                  />
                </label>
              ))}
            </AddonButton>
            {d.to_invoice && Number(d.to_invoice.hours) > 0 && (
              <AddonButton
                path={`${base}/invoice`}
                page={page}
                label={`Facturer ${d.to_invoice.hours} h (${money(d.to_invoice.amount)} HT)`}
                ok="Facture créée."
                primary
              />
            )}
          </section>
        )}
        <section className="card overflow-x-auto p-4">
          {d.entries.length === 0 ? (
            <p className="text-sm text-muted">Aucun temps saisi.</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-muted">
                  <th className="py-1 pr-2">Date</th>
                  <th className="pr-2">Personne</th>
                  <th className="pr-2">Tâche / note</th>
                  <th className="pr-2 text-right">Heures</th>
                  <th className="pr-2">Facture</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {d.entries.map((e) => (
                  <tr key={e.id} className="border-t border-line">
                    <td className="py-1 pr-2">{formatDate(e.date, "fr")}</td>
                    <td className="pr-2">{e.user}</td>
                    <td className="pr-2">
                      {e.task}
                      {e.task && e.note && " · "}
                      <span className="text-muted">{e.note}</span>
                    </td>
                    <td className="pr-2 text-right tabular-nums">{e.hours}</td>
                    <td className="pr-2 text-muted">{e.invoice || (e.billable ? "à facturer" : "non facturable")}</td>
                    <td>
                      {!e.invoice && (
                        <AddonButton
                          path={`/projects_timesheet_billing/entries/${e.id}/delete`}
                          page={page}
                          label="Retirer"
                        />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}
