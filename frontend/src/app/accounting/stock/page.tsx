import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Écritures de stock" };

type Row = {
  id: number;
  date: string;
  kind: string;
  kind_code: string;
  product: string;
  quantity: string;
  unit_cost: string;
  amount: string;
  sign: number;
  state: string;
  entry: string;
  error: string;
};
const KIND: Record<string, string> = {
  receipt: "Entrée",
  issue: "Sortie / vente",
  adjustment: "Ajustement d'inventaire",
  loss: "Perte",
  consumption: "Consommation",
  production: "Production",
  return: "Retour client",
};
const fmt = (v: string) => Number(v).toLocaleString("fr-FR");

/** Add-on stock_valuation_accounting: every stock move posted at average cost (permanent inventory). */
export default async function StockPostingsPage() {
  let d: { items: Row[]; blocked: number; stock_value: string; can_retry: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    d = await request("GET", `/stock_valuation_accounting/postings?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Comptabilité", href: "/apps/accounting" }, { label: "Stock" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-xl font-semibold">Écritures de stock</h1>
          <span className="text-sm text-muted">Valeur du stock au coût moyen : {fmt(d.stock_value)} XAF</span>
          {d.can_retry && d.blocked > 0 && (
            <span className="ml-auto">
              <AddonButton
                path="/stock_valuation_accounting/retry"
                page="/accounting/stock"
                label={`Reprendre ${d.blocked} mouvement(s) bloqué(s)`}
                fields={{ entity: eid }}
                ok="Reprise faite."
                primary
              />
            </span>
          )}
        </div>
        {d.items.length === 0 && (
          <p className="text-muted">
            Aucun mouvement comptabilisé. Les entrées et sorties de stock s&apos;afficheront ici.
          </p>
        )}
        <ul className="flex flex-col gap-1">
          {d.items.map((r) => (
            <li key={r.id} className="card flex flex-wrap items-baseline gap-x-3 p-3 text-sm">
              <span className="w-24 text-muted">{formatDate(r.date, "fr")}</span>
              <span className="min-w-48 flex-1">
                <span className="font-medium">{r.product}</span> · {KIND[r.kind_code] ?? r.kind}
                <span className="block text-xs text-muted">
                  {fmt(r.quantity)} × {fmt(r.unit_cost)} XAF
                </span>
              </span>
              <span className={`tabular-nums ${r.sign > 0 ? "text-success" : ""}`}>
                {r.sign > 0 ? "+" : "−"}
                {fmt(r.amount)} XAF
              </span>
              <span className={r.state === "blocked" ? "text-danger" : "text-muted"}>
                {r.state === "blocked" ? "Bloqué" : r.entry}
              </span>
              {r.error && <span className="w-full text-xs text-danger">{r.error}</span>}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
