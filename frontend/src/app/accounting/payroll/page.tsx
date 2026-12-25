import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Écritures de paie" };

type Row = {
  id: string;
  month: string;
  state: string;
  state_label: string;
  error: string;
  entry_id: string;
  entry_number: string;
  amount: string | null;
};
const money = (v: string | null) => (v == null ? "" : `${Number(v).toLocaleString("fr-FR")} XAF`);

/** Add-on accounting_payroll: one entry per closed pay month; blocked months show why. */
export default async function PayrollEntriesPage() {
  let data: { items: Row[]; can_post: boolean };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/accounting_payroll/periods?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Comptabilité", href: "/accounting" }, { label: "Écritures de paie" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Écritures de paie</h1>
        <p className="text-sm text-muted">
          Une écriture par mois de paie clôturé : charges au débit, organismes et net à payer au crédit.
        </p>
        {data.items.length === 0 && <p className="text-muted">Aucun mois de paie clôturé.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((r) => (
            <li key={r.id} className="card flex flex-wrap items-center gap-2 p-3 text-sm">
              <span className="w-20 font-medium">{r.month}</span>
              <span
                className={r.state === "blocked" ? "text-danger" : r.state === "posted" ? "text-success" : "text-muted"}
              >
                {r.state_label}
              </span>
              {r.entry_id && (
                <Link href={`/accounting/entries/${r.entry_id}`} className="text-brand underline">
                  {r.entry_number || "Écriture"}
                </Link>
              )}
              <span className="text-muted">{r.state === "posted" && `net ${money(r.amount)}`}</span>
              {data.can_post && r.state !== "posted" && (
                <span className="ml-auto">
                  <AddonButton
                    path={`/accounting_payroll/periods/${r.id}/post`}
                    page="/accounting/payroll"
                    label="Passer l'écriture"
                    ok="Écriture passée."
                  />
                </span>
              )}
              {r.error && <span className="w-full text-xs text-danger">{r.error}</span>}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
