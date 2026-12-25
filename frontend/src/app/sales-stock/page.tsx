import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Sorties de stock des ventes" };

type Row = {
  id: number;
  number: string;
  customer: string;
  date: string;
  kind: "issue" | "return";
  state: "done" | "failed" | "skipped";
  moves: number | unknown[];
  error: string;
  attempts: number;
};

const STATE = {
  done: ["Sorti", "text-success"],
  failed: ["En échec", "text-danger"],
  skipped: ["Sans article stocké", "text-muted"],
};

/** Add-on sales_stock: the stock issues (and returns) made from posted invoices. */
export default async function SalesStockPage() {
  let data: { items: Row[]; failed: number };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/sales_stock/issues?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Ventes", href: "/apps/sales" },
          { label: "Sorties de stock" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Sorties de stock des ventes</h1>
        <p className="text-sm text-muted">
          Chaque facture validée sort ses articles du stock ; une annulation les remet.
          {data.failed > 0 && <strong className="text-danger"> {data.failed} en échec.</strong>}
        </p>
        {data.items.length === 0 && <p className="text-muted">Aucune facture traitée.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((r) => {
            const [label, cls] = STATE[r.state];
            return (
              <li key={r.id} className="card flex flex-col gap-1 p-3">
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="font-medium">{r.number}</span>
                  <span className="text-sm text-muted">{r.customer}</span>
                  <span className="text-sm text-muted">{r.kind === "return" ? "Retour" : "Sortie"}</span>
                  <span className={`ml-auto text-sm ${cls}`}>{label}</span>
                </div>
                {r.state === "failed" && (
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm text-danger">{r.error}</span>
                    {r.kind === "issue" && (
                      <AddonButton path={`/sales_stock/issues/${r.id}/retry`} page="/sales-stock" label="Réessayer" />
                    )}
                  </div>
                )}
                {r.state === "done" && (
                  <span className="text-xs text-muted">
                    {Array.isArray(r.moves) ? r.moves.length : r.moves} mouvement(s)
                  </span>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </>
  );
}
