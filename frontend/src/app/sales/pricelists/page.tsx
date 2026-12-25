import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { Picker } from "@/components/picker";

export const metadata: Metadata = { title: "Listes de prix" };

type Item = { id: number; product: string; min_quantity: string; price: string; discount_percent: string };
type List = {
  id: number;
  name: string;
  is_default: boolean;
  active: boolean;
  items: Item[];
  customers: { id: string; name: string }[];
};
type Opt = { id: string; name: string };
const fmt = (v: string) => Number(v).toLocaleString("fr-FR");

/** Add-on sales_pricelists: prices per customer and volume discounts, applied to new sales lines. */
export default async function PricelistsPage() {
  let d: { items: List[]; can_manage: boolean; products?: Opt[]; customers?: Opt[] };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    d = await request("GET", `/sales_pricelists/lists?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/sales/pricelists";
  const products = d.products ?? [];
  const customers = d.customers ?? [];
  return (
    <>
      <ControlPanel crumbs={[{ label: "Ventes", href: "/apps/sales" }, { label: "Listes de prix" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Listes de prix</h1>
        <p className="text-sm text-muted">
          Le prix d&apos;une ligne de vente vient de la liste du client, sinon de la liste par défaut. Un prix saisi à
          la main est toujours gardé.
        </p>
        {d.can_manage && (
          <AddonButton
            path="/sales_pricelists/lists"
            page={page}
            label="Créer la liste"
            fields={{ entity: eid }}
            ok="Liste créée."
          >
            <label className="flex flex-1 flex-col text-xs text-muted">
              Nouvelle liste
              <input name="name" required placeholder="Grossistes" className="input text-sm text-fg" />
            </label>
            <label className="flex items-center gap-1 self-end pb-2 text-sm">
              <input type="checkbox" name="is_default" value="true" /> Par défaut
            </label>
          </AddonButton>
        )}
        {d.items.length === 0 && <p className="text-muted">Aucune liste de prix.</p>}
        {d.items.map((l) => (
          <section key={l.id} className="card flex flex-col gap-3 p-4">
            <h2 className="font-semibold">
              {l.name}{" "}
              {l.is_default && (
                <span className="ms-2 rounded-full bg-brand-subtle px-2 py-0.5 text-xs text-brand">par défaut</span>
              )}
            </h2>
            {l.items.length > 0 && (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-muted">
                    <th className="py-1">Article</th>
                    <th>À partir de</th>
                    <th className="text-right">Prix</th>
                    <th className="text-right">Remise</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {l.items.map((i) => (
                    <tr key={i.id} className="border-t border-line">
                      <td className="py-1">{i.product}</td>
                      <td>{i.min_quantity}</td>
                      <td className="text-right tabular-nums">{i.price ? `${fmt(i.price)} XAF` : "prix catalogue"}</td>
                      <td className="text-right">{Number(i.discount_percent) ? `${i.discount_percent} %` : "—"}</td>
                      <td className="text-right">
                        {d.can_manage && (
                          <AddonButton path={`/sales_pricelists/items/${i.id}/delete`} page={page} label="Retirer" />
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
            {d.can_manage && (
              <AddonButton
                path={`/sales_pricelists/lists/${l.id}/items`}
                page={page}
                label="Ajouter"
                ok="Ligne ajoutée."
              >
                <label className="flex flex-col text-xs text-muted">
                  Article
                  <Picker
                    name="product"
                    options={products.map((p) => ({ value: p.id, label: p.name }))}
                    placeholder="Tous les articles"
                    className="w-56 text-sm text-fg"
                  />
                </label>
                <label className="flex flex-col text-xs text-muted">
                  À partir de
                  <input
                    name="min_quantity"
                    defaultValue="1"
                    inputMode="decimal"
                    className="input w-20 text-sm text-fg"
                  />
                </label>
                <label className="flex flex-col text-xs text-muted">
                  Prix
                  <input name="price" inputMode="decimal" className="input w-28 text-sm text-fg" />
                </label>
                <label className="flex flex-col text-xs text-muted">
                  Remise %
                  <input name="discount_percent" inputMode="decimal" className="input w-20 text-sm text-fg" />
                </label>
              </AddonButton>
            )}
            <p className="text-sm">
              <span className="text-muted">Clients : </span>
              {l.customers.length
                ? l.customers.map((c) => c.name).join(", ")
                : l.is_default
                  ? "tous les autres"
                  : "aucun"}
            </p>
            {d.can_manage && customers.length > 0 && (
              <AddonButton
                path={`/sales_pricelists/lists/${l.id}/customers`}
                page={page}
                label="Attribuer"
                ok="Client attribué."
              >
                <Picker
                  name="customer"
                  options={customers.map((c) => ({ value: c.id, label: c.name }))}
                  label="Client"
                  className="w-64 text-sm"
                />
              </AddonButton>
            )}
          </section>
        ))}
      </div>
    </>
  );
}
