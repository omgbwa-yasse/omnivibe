import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Remboursements mobile money" };

type Loan = {
  id: string;
  number: string;
  member: string;
  amount: string;
  due_date: string | null;
  has_phone: boolean;
  open: boolean;
};
type Req = {
  id: number;
  loan: string;
  member: string;
  amount: string;
  due_date: string | null;
  state: "requested" | "repaid" | "failed" | "cancelled";
  sms_state: string;
  error: string;
};

const fmt = (v: string) => Number(v).toLocaleString("fr-FR");
const day = (d: string | null) => (d ? new Date(d).toLocaleDateString("fr-FR") : "");
const STATE = {
  requested: ["Lien envoyé", "text-muted"],
  repaid: ["Remboursé", "text-success"],
  failed: ["À régulariser", "text-danger"],
  cancelled: ["Remplacé", "text-muted"],
};

/** Add-on microfinance_mobile_money: links for the instalments due, and the repayments they became. */
export default async function MicrofinanceMobileMoneyPage() {
  let data: { items: Req[]; loans: Loan[]; failed: number; open: number };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request("GET", `/microfinance_mobile_money/requests?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/microfinance/mobile-money";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Microfinance", href: "/apps/microfinance" },
          { label: "Mobile money" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Remboursements mobile money</h1>
        <p className="text-sm text-muted">
          Le sociétaire reçoit un lien ; dès que l&apos;opérateur confirme, l&apos;échéance est remboursée.
        </p>
        <section className="card flex flex-col gap-2 p-4">
          <h2 className="font-semibold">Échéances à encaisser</h2>
          {data.loans.length === 0 && <p className="text-sm text-muted">Aucune échéance due.</p>}
          {data.loans.map((l) => (
            <div key={l.id} className="flex flex-wrap items-center gap-2 border-t border-line pt-2">
              <span className="font-medium">{l.number}</span>
              <span className="text-sm text-muted">{l.member}</span>
              <span className="text-sm">{fmt(l.amount)}</span>
              <span className="text-xs text-muted">{day(l.due_date)}</span>
              <div className="ml-auto">
                <AddonButton
                  path={`/microfinance_mobile_money/loans/${l.id}/link`}
                  page={page}
                  label={l.open ? "Renvoyer le lien" : "Envoyer le lien"}
                  ok={l.has_phone ? "Lien envoyé par SMS." : "Lien créé (pas de numéro)."}
                />
              </div>
            </div>
          ))}
        </section>
        {data.items.length > 0 && (
          <section className="card flex flex-col gap-2 p-4">
            <h2 className="font-semibold">Liens envoyés</h2>
            {data.items.map((r) => {
              const [label, cls] = STATE[r.state];
              return (
                <div key={r.id} className="flex flex-col gap-1 border-t border-line pt-2">
                  <div className="flex flex-wrap items-baseline gap-2">
                    <span className="font-medium">{r.loan}</span>
                    <span className="text-sm text-muted">{r.member}</span>
                    <span className="text-sm">{fmt(r.amount)}</span>
                    <span className={`ml-auto text-sm ${cls}`}>{label}</span>
                  </div>
                  {r.state === "failed" && (
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm text-danger">{r.error}</span>
                      <AddonButton
                        path={`/microfinance_mobile_money/requests/${r.id}/retry`}
                        page={page}
                        label="Réessayer"
                      />
                    </div>
                  )}
                </div>
              );
            })}
          </section>
        )}
      </div>
    </>
  );
}
