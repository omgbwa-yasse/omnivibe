import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Engagements des achats" };

type Row = {
  id: string;
  date: string;
  label: string;
  supplier: string;
  line: string;
  amount: string;
  state: string;
  state_label: string;
  over: boolean;
};

/** Add-on budgets_purchases: credit reserved by the confirmed purchase orders. */
export default async function PurchaseCommitmentsPage() {
  let items: Row[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    items = (await request<{ items: Row[] }>("GET", `/budgets_purchases/commitments?entity=${entity.id}`)).items;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const open = items.filter((r) => r.state === "open").reduce((t, r) => t + Number(r.amount), 0);
  return (
    <>
      <ControlPanel crumbs={[{ label: "Budgets", href: "/budgets" }, { label: "Engagements des achats" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Engagements des achats</h1>
        <p className="text-sm text-muted">
          Chaque bon de commande confirmé réserve son montant sur la ligne de budget. Engagé en cours :{" "}
          <strong className="text-fg">{open.toLocaleString("fr-FR")} XAF</strong>
        </p>
        {items.length === 0 && <p className="text-muted">Aucun bon de commande engagé.</p>}
        <ul className="flex flex-col gap-1">
          {items.map((r) => (
            <li key={r.id} className="card flex flex-wrap items-baseline gap-x-3 gap-y-1 p-3 text-sm">
              <span className="w-24 text-muted">{formatDate(r.date, "fr")}</span>
              <span className="min-w-48 flex-1">
                <span className="font-medium">{r.label}</span> · {r.supplier}
                <span className="block text-xs text-muted">{r.line}</span>
              </span>
              <span className="tabular-nums">{Number(r.amount).toLocaleString("fr-FR")} XAF</span>
              <span className={r.over ? "font-medium text-danger" : "text-muted"}>
                {r.state_label}
                {r.over && " · dépassement"}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
