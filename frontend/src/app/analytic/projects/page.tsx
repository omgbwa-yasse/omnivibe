import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Projets en analytique" };

type Row = {
  id: string;
  code: string;
  name: string;
  status: string;
  budget: string;
  income: string;
  charges: string;
  direct: string;
  margin: string;
  consumed: number | null;
};
const fmt = (v: string) => Number(v).toLocaleString("fr-FR");

/** Add-on analytic_projects: income, charges and margin of each project (its analytic section). */
export default async function AnalyticProjectsPage() {
  let d: { items: Row[]; can_sync: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    d = await request("GET", `/analytic_projects/projects?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Analytique", href: "/analytic" }, { label: "Projets" }]} />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Rentabilité des projets</h1>
          {d.can_sync && (
            <span className="ml-auto">
              <AddonButton
                path="/analytic_projects/sync"
                page="/analytic/projects"
                label="Créer les sections manquantes"
                fields={{ entity: eid }}
                ok="Sections à jour."
              />
            </span>
          )}
        </div>
        <p className="text-sm text-muted">
          Chaque projet est une section de l&apos;axe « Projets ». Les factures et commandes nées d&apos;un projet y
          sont affectées d&apos;office.
        </p>
        {d.items.length === 0 ? (
          <p className="text-muted">Aucun projet.</p>
        ) : (
          <div className="card overflow-x-auto p-4">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-muted">
                  <th className="py-1">Projet</th>
                  <th className="text-right">Budget</th>
                  <th className="text-right">Produits</th>
                  <th className="text-right">Charges</th>
                  <th className="text-right">Dépenses directes</th>
                  <th className="text-right">Marge</th>
                  <th className="text-right">Budget consommé</th>
                </tr>
              </thead>
              <tbody>
                {d.items.map((r) => (
                  <tr key={r.id} className="border-t border-line">
                    <td className="py-1">
                      <Link href={`/projects/${r.id}`} className="text-brand hover:underline">
                        {r.code}
                      </Link>{" "}
                      {r.name}
                    </td>
                    <td className="text-right tabular-nums">{fmt(r.budget)}</td>
                    <td className="text-right tabular-nums">{fmt(r.income)}</td>
                    <td className="text-right tabular-nums">{fmt(r.charges)}</td>
                    <td className="text-right tabular-nums">{fmt(r.direct)}</td>
                    <td className={`text-right tabular-nums ${Number(r.margin) < 0 ? "text-danger" : ""}`}>
                      {fmt(r.margin)}
                    </td>
                    <td
                      className={`text-right ${r.consumed != null && r.consumed > 100 ? "text-danger" : "text-muted"}`}
                    >
                      {r.consumed == null ? "—" : `${r.consumed} %`}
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
