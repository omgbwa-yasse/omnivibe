import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Entonnoir et prévisions" };

type Step = {
  stage_id: number;
  stage: string;
  kind: string;
  reached: number;
  open: number;
  amount: string;
  weighted: string;
  conversion: number | null;
};
type Month = { month: string; count: number; amount: string; weighted: string; won: string };

const fmt = (v: string | number) => Number(v).toLocaleString("fr-FR", { maximumFractionDigits: 0 });

/** R01 funnel (conversion per stage) and R02 forecast (weighted pipeline by expected closing month). */
export default async function CrmReports() {
  let funnel: Step[];
  let forecast: Month[];
  let currency = "XAF";
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    currency = entity.currency;
    [funnel, forecast] = await Promise.all([
      request<{ data: Step[] }>("GET", `/crm/reports/funnel?entity=${entity.id}`).then((r) => r.data),
      request<{ data: Month[] }>("GET", `/crm/reports/forecast?entity=${entity.id}`).then((r) => r.data),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const top = Math.max(1, ...funnel.map((s) => s.reached));
  const peak = Math.max(1, ...forecast.map((m) => Number(m.amount)));
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "CRM", href: "/apps/crm" },
          { label: "Entonnoir et prévisions" },
        ]}
      />
      <div className="grid gap-6 p-4 lg:grid-cols-2">
        <section className="card flex flex-col gap-3 p-4" aria-labelledby="funnel">
          <h2 id="funnel" className="font-semibold">
            Entonnoir de conversion
          </h2>
          <table className="w-full text-sm">
            <thead className="text-left text-muted">
              <tr>
                <th className="py-1">Étape</th>
                <th>Atteinte</th>
                <th className="w-1/3" aria-label="Barre" />
                <th className="text-right">Passage à la suivante</th>
              </tr>
            </thead>
            <tbody>
              {funnel.map((s) => (
                <tr key={s.stage_id} className="border-t border-line">
                  <td className="py-1.5">{s.stage}</td>
                  <td className="tabular-nums">{s.reached}</td>
                  <td>
                    <div className="h-2 rounded bg-brand" style={{ width: `${(s.reached / top) * 100}%` }} />
                  </td>
                  <td className="text-right tabular-nums">{s.conversion === null ? "—" : `${s.conversion} %`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <section className="card flex flex-col gap-3 p-4" aria-labelledby="forecast">
          <h2 id="forecast" className="font-semibold">
            Prévisions par mois de clôture ({currency})
          </h2>
          <table className="w-full text-sm">
            <thead className="text-left text-muted">
              <tr>
                <th className="py-1">Mois</th>
                <th className="text-right">Affaires</th>
                <th className="text-right">Montant</th>
                <th className="text-right">Pondéré</th>
                <th className="text-right">Gagné</th>
                <th className="w-1/4" aria-label="Barre" />
              </tr>
            </thead>
            <tbody>
              {forecast.map((m) => (
                <tr key={m.month} className="border-t border-line">
                  <td className="py-1.5">{m.month}</td>
                  <td className="text-right tabular-nums">{m.count}</td>
                  <td className="text-right tabular-nums">{fmt(m.amount)}</td>
                  <td className="text-right tabular-nums">{fmt(m.weighted)}</td>
                  <td className="text-right tabular-nums">{fmt(m.won)}</td>
                  <td className="pl-2">
                    <div className="h-2 rounded bg-brand/40" style={{ width: `${(Number(m.amount) / peak) * 100}%` }}>
                      <div
                        className="h-2 rounded bg-brand"
                        style={{ width: `${Number(m.amount) ? (Number(m.weighted) / Number(m.amount)) * 100 : 0}%` }}
                      />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-xs text-muted">
            Les affaires dont la date de clôture est dépassée sont comptées dans le mois en cours.
          </p>
        </section>
      </div>
    </>
  );
}
