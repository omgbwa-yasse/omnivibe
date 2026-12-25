import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Écritures des ventes et achats" };

const KIND: Record<string, string> = {
  invoice: "Facture",
  credit_note: "Avoir",
  cancel: "Annulation",
  reception: "Réception d'achat",
};

type Row = {
  kind: string;
  id: number;
  source: string;
  kind_label: string;
  label: string;
  amount: string;
  state: "done" | "failed";
  error: string;
  entry_number: string;
};

/** Add-on accounting_sales_purchases: the entries generated from invoices and receptions. */
export default async function PostingsPage() {
  let data: { items: Row[]; failed: number; done: number };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/accounting_sales_purchases/postings?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Comptabilité", href: "/apps/accounting" },
          { label: "Écritures automatiques" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Écritures automatiques</h1>
        <p className="text-sm text-muted">
          {data.done} passée(s){data.failed > 0 && <strong className="text-danger"> · {data.failed} en échec</strong>}
        </p>
        {data.items.length === 0 && <p className="text-muted">Aucune écriture générée.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((p) => (
            <li key={p.id} className="card flex flex-col gap-1 p-3">
              <div className="flex flex-wrap items-baseline gap-2">
                <span className="font-medium">{p.label}</span>
                <span className="text-sm text-muted">{KIND[p.kind] ?? p.kind_label}</span>
                <span className="ml-auto text-sm">{Number(p.amount).toLocaleString("fr-FR")}</span>
              </div>
              {p.state === "done" ? (
                <span className="text-xs text-success">✓ {p.entry_number || "Écriture passée"}</span>
              ) : (
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-sm text-danger">{p.error}</span>
                  <AddonButton
                    path={`/accounting_sales_purchases/postings/${p.id}/retry`}
                    page="/accounting/postings"
                    label="Réessayer"
                  />
                </div>
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
