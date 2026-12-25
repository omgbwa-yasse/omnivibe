import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Facturation des contrats" };

type Row = {
  id: number;
  contract: string;
  title: string;
  party: string;
  due_on: string;
  period_end: string;
  amount: string;
  state: string;
  state_label: string;
  invoice: string;
};

/** Add-on contracts_billing: billing schedule drawn from the contracts; due installments become invoices. */
export default async function ContractBillingPage({ searchParams }: { searchParams: Promise<{ state?: string }> }) {
  const { state = "planned" } = await searchParams;
  let data: { items: Row[]; due: number; can_run: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    data = await request("GET", `/contracts_billing/installments?entity=${eid}&state=${encodeURIComponent(state)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const tabs: [string, string][] = [
    ["planned", "À venir"],
    ["invoiced", "Facturées"],
    ["cancelled", "Annulées"],
  ];
  const today = new Date().toISOString().slice(0, 10);
  return (
    <>
      <ControlPanel crumbs={[{ label: "Contrats", href: "/apps/contracts" }, { label: "Facturation" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Facturation des contrats</h1>
          {data.can_run && data.due > 0 && (
            <span className="ml-auto">
              <AddonButton
                path="/contracts_billing/run"
                page="/contracts/billing"
                label={`Facturer les ${data.due} échéances dues`}
                fields={{ entity: eid }}
                ok="Factures créées."
                primary
              />
            </span>
          )}
        </div>
        <nav aria-label="État des échéances" className="flex gap-1">
          {tabs.map(([k, label]) => (
            <a
              key={k}
              href={`/contracts/billing?state=${k}`}
              aria-current={state === k ? "page" : undefined}
              className={`rounded-md px-3 py-1 text-sm ${state === k ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
            >
              {label}
            </a>
          ))}
        </nav>
        {data.items.length === 0 && (
          <p className="text-muted">Aucune échéance. L&apos;échéancier se crée à la signature du contrat.</p>
        )}
        <ul className="flex flex-col gap-1">
          {data.items.map((r) => (
            <li key={r.id} className="card flex flex-wrap items-baseline gap-x-3 gap-y-1 p-3 text-sm">
              <span
                className={`w-28 ${r.state === "planned" && r.due_on <= today ? "font-medium text-warning" : "text-muted"}`}
              >
                {formatDate(r.due_on, "fr")}
              </span>
              <span className="min-w-48 flex-1">
                <span className="font-medium">{r.party}</span> · {r.title}
                <span className="block text-xs text-muted">
                  {r.contract} · jusqu&apos;au {formatDate(r.period_end, "fr")}
                </span>
              </span>
              <span className="tabular-nums">{Number(r.amount).toLocaleString("fr-FR")} XAF</span>
              <span className="text-muted">{r.invoice || r.state_label}</span>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
