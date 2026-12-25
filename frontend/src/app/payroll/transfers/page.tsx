import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Virements des salaires" };

type Batch = {
  id: number;
  channel: "bank" | "mobile_money";
  channel_label: string;
  state: "draft" | "exported" | "executed";
  state_label: string;
  count: number;
  total: string;
  reference: string;
  executed_on: string | null;
  account: string;
};
type Period = {
  period_id: string;
  label: string;
  payment_date: string;
  batches: Batch[];
  missing: { employee_id: string; name: string; amount: string }[];
};
type Account = { id: string; name: string; kind: string };

const fmt = (v: string) => Number(v).toLocaleString("fr-FR");

/** Add-on payroll_bank_transfer: transfer batches of closed pay periods, file, then payment in Treasury. */
export default async function TransfersPage() {
  let data: { periods: Period[]; accounts: Account[] };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/payroll_bank_transfer/periods?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Paie", href: "/apps/payroll" },
          { label: "Virements" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Virements des salaires</h1>
        <p className="text-sm text-muted">Périodes clôturées : préparez, téléchargez le fichier, puis marquez payé.</p>
        {data.periods.length === 0 && <p className="text-muted">Aucune période clôturée.</p>}
        {data.periods.map((p) => {
          const frozen = p.batches.some((b) => b.state === "executed");
          return (
            <section key={p.period_id} className="card flex flex-col gap-3 p-4">
              <header className="flex flex-wrap items-center gap-2">
                <h2 className="font-semibold">Paie {p.label}</h2>
                {!frozen && (
                  <div className="ml-auto">
                    <AddonButton
                      path={`/payroll_bank_transfer/periods/${p.period_id}/prepare`}
                      page="/payroll/transfers"
                      label={p.batches.length ? "Recalculer" : "Préparer"}
                      ok="Lots prêts."
                    />
                  </div>
                )}
              </header>
              {p.missing.length > 0 && (
                <p className="text-sm text-warning">
                  Sans coordonnées de paiement : {p.missing.map((m) => m.name).join(", ")}
                </p>
              )}
              {p.batches.map((b) => {
                const accounts = data.accounts.filter(
                  (a) => a.kind === (b.channel === "bank" ? "bank" : "mobile_money"),
                );
                return (
                  <div key={b.id} className="flex flex-col gap-2 border-t border-line pt-2">
                    <div className="flex flex-wrap items-baseline gap-2">
                      <span className="font-medium">{b.channel === "bank" ? "Virement bancaire" : "Mobile money"}</span>
                      <span className="text-sm text-muted">{b.count} salarié(s)</span>
                      <span className={`text-sm ${b.state === "executed" ? "text-success" : "text-muted"}`}>
                        {b.state === "executed"
                          ? `Payé le ${new Date(b.executed_on ?? "").toLocaleDateString("fr-FR")} (${b.account})`
                          : b.state === "exported"
                            ? "Fichier téléchargé"
                            : "Brouillon"}
                      </span>
                      <span className="ml-auto font-medium">{fmt(b.total)}</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <a href={`/payroll/transfers/file/${b.id}`} className="btn-secondary">
                        Fichier
                      </a>
                      {b.channel === "bank" && accounts.length > 0 && (
                        <a
                          href={`/payroll/transfers/file/${b.id}?format=sepa&account=${accounts[0].id}`}
                          className="btn-secondary"
                        >
                          SEPA
                        </a>
                      )}
                      {b.state !== "executed" && accounts.length > 0 && (
                        <AddonButton
                          path={`/payroll_bank_transfer/batches/${b.id}/execute`}
                          page="/payroll/transfers"
                          label="Marquer payé"
                          ok="Paiement enregistré en trésorerie."
                        >
                          <label className="sr-only" htmlFor={`acc-${b.id}`}>
                            Compte débité
                          </label>
                          <select id={`acc-${b.id}`} name="account_id" className="input w-auto">
                            {accounts.map((a) => (
                              <option key={a.id} value={a.id}>
                                {a.name}
                              </option>
                            ))}
                          </select>
                        </AddonButton>
                      )}
                    </div>
                  </div>
                );
              })}
            </section>
          );
        })}
      </div>
    </>
  );
}
