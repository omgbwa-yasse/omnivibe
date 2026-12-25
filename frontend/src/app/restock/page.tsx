import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Réassort" };

type Line = {
  product_id: string;
  product: string;
  code: string;
  available: string;
  on_order: string;
  quantity: string;
  unit_price?: string;
  amount?: string;
};
type Group = { supplier_id: string; supplier: string; warehouse: string; lines: Line[]; total: string };

const fmt = (v: string) => Number(v).toLocaleString("fr-FR");

/** Add-on purchases_stock: what to order to get back above the reorder rules, by supplier. */
export default async function RestockPage() {
  let data: { suppliers: Group[]; without_supplier: Line[] };
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    data = await request("GET", `/purchases_stock/proposal?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const empty = data.suppliers.length === 0 && data.without_supplier.length === 0;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Achats", href: "/apps/purchases" },
          { label: "Réassort" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Réassort</h1>
          {data.suppliers.length > 0 && (
            <div className="ml-auto">
              <AddonButton
                path="/purchases_stock/orders"
                page="/restock"
                label="Créer les commandes"
                fields={{ entity: entityId }}
                ok="Brouillons créés."
                primary
              />
            </div>
          )}
        </div>
        <p className="text-sm text-muted">Articles sous le minimum, déduction faite de ce qui est déjà commandé.</p>
        {empty && <p className="text-muted">Rien à commander.</p>}
        {data.suppliers.map((g) => (
          <section key={`${g.supplier_id}-${g.warehouse}`} className="card flex flex-col gap-2 p-4">
            <header className="flex flex-wrap items-baseline gap-2">
              <h2 className="font-semibold">{g.supplier}</h2>
              <span className="text-sm text-muted">{g.warehouse}</span>
              <span className="ml-auto font-medium">{fmt(g.total)}</span>
            </header>
            <table className="w-full text-sm">
              <thead className="text-left text-muted">
                <tr>
                  <th className="font-normal">Article</th>
                  <th className="pl-3 text-right font-normal">Dispo</th>
                  <th className="pl-3 text-right font-normal">Qté</th>
                  <th className="pl-3 text-right font-normal">Montant</th>
                </tr>
              </thead>
              <tbody>
                {g.lines.map((l) => (
                  <tr key={l.product_id} className="border-t border-line">
                    <td>{l.product}</td>
                    <td className="pl-3 text-right">{l.available}</td>
                    <td className="pl-3 text-right font-medium">{l.quantity}</td>
                    <td className="pl-3 text-right whitespace-nowrap">{l.amount ? fmt(l.amount) : ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        ))}
        {data.without_supplier.length > 0 && (
          <section className="card flex flex-col gap-1 p-4">
            <h2 className="font-semibold">Sans prix fournisseur</h2>
            {data.without_supplier.map((l) => (
              <p key={l.product_id} className="text-sm">
                {l.product} — {l.quantity} à commander
              </p>
            ))}
          </section>
        )}
      </div>
    </>
  );
}
