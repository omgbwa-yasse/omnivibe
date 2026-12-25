import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";

export const metadata: Metadata = { title: "Bordereau d'assureur" };

type Line = {
  id: number;
  invoice: string;
  date: string;
  label: string;
  amount: string;
  accepted: string | null;
  reason: string;
};
type Claim = {
  id: number;
  number: string;
  insurer: string;
  until: string;
  state: string;
  state_label: string;
  total: string;
  accepted: string;
  rejected: string;
  reference: string;
  lines: Line[];
  can_act: boolean;
};
const money = (v: string) => `${Number(v).toLocaleString("fr-FR")} XAF`;

/** Add-on hospital_insurance_billing: one claim form, its sending and its settlement line by line. */
export default async function ClaimPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let c: Claim;
  try {
    if (!/^\d+$/.test(id)) throw new Error("Not found");
    c = await request<Claim>("GET", `/hospital_insurance_billing/claims/${id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/hospital/claims/${c.id}`;
  const lines = (
    <table className="w-full text-sm">
      <thead>
        <tr className="text-left text-muted">
          <th className="py-1 pr-2">Facture</th>
          <th className="pr-2">Libellé</th>
          <th className="pr-2 text-right">Montant</th>
          <th className="pr-2">
            {c.state === "submitted" ? "Accepté" : c.state === "settled" ? "Accepté / motif" : ""}
          </th>
        </tr>
      </thead>
      <tbody>
        {c.lines.map((l) => (
          <tr key={l.id} className="border-t border-line align-top">
            <td className="py-1 pr-2 font-mono">{l.invoice}</td>
            <td className="pr-2">{l.label}</td>
            <td className="pr-2 text-right tabular-nums">{money(l.amount)}</td>
            <td className="pr-2">
              {c.state === "submitted" && c.can_act && (
                <span className="flex flex-wrap gap-1">
                  <input
                    form="settle"
                    name={`accepted_${l.id}`}
                    defaultValue={l.amount}
                    inputMode="decimal"
                    aria-label={`Montant accepté ${l.invoice}`}
                    className="input w-28"
                  />
                  <input
                    form="settle"
                    name={`reason_${l.id}`}
                    placeholder="Motif si rejet"
                    aria-label={`Motif du rejet ${l.invoice}`}
                    className="input w-40"
                  />
                </span>
              )}
              {c.state === "settled" && (
                <span>
                  {money(l.accepted ?? "0")}
                  {l.reason && <span className="text-danger"> · {l.reason}</span>}
                </span>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: "Bordereaux des assureurs", href: "/hospital/claims" }, { label: c.number }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">
            {c.number} · {c.insurer}
          </h1>
          <a href={`/hospital/claims/${c.id}/export`} className="btn-secondary ml-auto">
            Télécharger (CSV)
          </a>
        </div>
        <p className="text-sm">
          {c.state_label} · total <strong>{money(c.total)}</strong>
          {c.state === "settled" && ` · accepté ${money(c.accepted)} · rejeté ${money(c.rejected)}`}
          {c.reference && ` · règlement ${c.reference}`}
        </p>
        <section className="card overflow-x-auto p-4">{lines}</section>
        {c.can_act && c.state === "draft" && (
          <AddonButton
            path={`/hospital_insurance_billing/claims/${c.id}/submit`}
            page={page}
            label="Marquer envoyé"
            ok="Bordereau envoyé."
            primary
          />
        )}
        {c.can_act && c.state === "submitted" && (
          <div>
            <AddonButton
              id="settle"
              path={`/hospital_insurance_billing/claims/${c.id}/settle`}
              page={page}
              label="Enregistrer le règlement"
              ok="Règlement enregistré."
              primary
            >
              <input
                name="reference"
                placeholder="Référence du virement"
                aria-label="Référence du règlement"
                className="input w-48"
              />
            </AddonButton>
          </div>
        )}
      </div>
    </>
  );
}
