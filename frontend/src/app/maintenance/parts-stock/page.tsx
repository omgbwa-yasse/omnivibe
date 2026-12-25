import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Pièces en stock" };

type Part = {
  id: string;
  code: string;
  name: string;
  product: { id: string; name: string } | null;
  explicit: boolean;
  available: string;
};
type Issue = {
  id: number;
  work_order: string;
  work_order_id: string;
  part: string;
  quantity: string;
  state: string;
  error: string;
};
type Data = {
  parts: Part[];
  issues: Issue[];
  products: { id: string; name: string }[];
  blocked: number;
  can_manage: boolean;
};

/** Add-on maintenance_stock: spare parts linked to stock articles; parts used leave the stock. */
export default async function PartsStockPage() {
  let d: Data;
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    d = await request("GET", `/maintenance_stock/parts?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/maintenance/parts-stock";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Maintenance", href: "/maintenance" }, { label: "Pièces en stock" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Pièces détachées en stock</h1>
          {d.can_manage && d.blocked > 0 && (
            <span className="ml-auto">
              <AddonButton
                path="/maintenance_stock/retry"
                page={page}
                label={`Reprendre ${d.blocked} sortie(s) bloquée(s)`}
                fields={{ entity: eid }}
                ok="Reprise faite."
                primary
              />
            </span>
          )}
        </div>
        <p className="text-sm text-muted">
          À la fin d&apos;un ordre de travail, les pièces consommées sortent du stock. Une pièce sans article relié
          reste bloquée.
        </p>
        <section className="card overflow-x-auto p-4">
          <h2 className="mb-2 font-semibold">Pièces et articles</h2>
          {d.parts.length === 0 && <p className="text-sm text-muted">Aucune pièce de rechange.</p>}
          <ul className="flex flex-col divide-y divide-line text-sm">
            {d.parts.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2">
                <span className="min-w-48 flex-1">
                  <span className="font-medium">{p.code}</span> {p.name}
                </span>
                {d.can_manage ? (
                  <AddonButton
                    path={`/maintenance_stock/parts/${p.id}/link`}
                    page={page}
                    label="Relier"
                    ok="Pièce reliée."
                  >
                    <select
                      name="product"
                      defaultValue={p.product?.id ?? ""}
                      className="input w-64 text-sm"
                      aria-label={`Article pour ${p.code}`}
                    >
                      <option value="">
                        {p.product && !p.explicit ? `${p.product.name} (même code)` : "— aucun —"}
                      </option>
                      {d.products.map((o) => (
                        <option key={o.id} value={o.id}>
                          {o.name}
                        </option>
                      ))}
                    </select>
                  </AddonButton>
                ) : (
                  <span className="text-muted">{p.product?.name ?? "non relié"}</span>
                )}
                <span className="w-24 text-right tabular-nums text-muted">
                  {p.product ? `${Number(p.available).toLocaleString("fr-FR")} en stock` : ""}
                </span>
              </li>
            ))}
          </ul>
        </section>
        {d.issues.length > 0 && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">Sorties de stock</h2>
            <ul className="flex flex-col gap-1 text-sm">
              {d.issues.map((i) => (
                <li key={i.id} className="flex flex-wrap gap-x-3">
                  <Link
                    href={`/maintenance/work-orders/${i.work_order_id}`}
                    className="w-32 text-brand hover:underline"
                  >
                    {i.work_order}
                  </Link>
                  <span className="flex-1">
                    {i.quantity} × {i.part}
                  </span>
                  <span className={i.state === "blocked" ? "text-danger" : "text-success"}>
                    {i.state === "blocked" ? i.error : "Sortie du stock"}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </>
  );
}
