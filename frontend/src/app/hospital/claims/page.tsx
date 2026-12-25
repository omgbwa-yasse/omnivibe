import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Bordereaux des assureurs" };

type Pending = { insurer_id: string; insurer: string; count: number; amount: string; oldest: string };
type Claim = {
  id: number;
  number: string;
  insurer: string;
  state: string;
  state_label: string;
  total: string;
  accepted: string;
  rejected: string;
};
type Rejection = {
  claim: string;
  invoice: string;
  label: string;
  amount: string;
  accepted: string;
  reason: string;
  balance: string;
};
const money = (v: string) => `${Number(v).toLocaleString("fr-FR")} XAF`;

/** Add-on hospital_insurance_billing: insurer invoices to claim, claim forms, rejections. */
export default async function ClaimsPage() {
  let data: { pending: Pending[]; items: Claim[]; rejections: Rejection[]; can_act: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    data = await request("GET", `/hospital_insurance_billing/claims?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/hospital/claims";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Hôpital", href: "/apps/hospital" }, { label: "Bordereaux des assureurs" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Bordereaux des assureurs</h1>
        <section className="card flex flex-col gap-2 p-4">
          <h2 className="font-semibold">À mettre sur un bordereau</h2>
          {data.pending.length === 0 && <p className="text-sm text-muted">Aucune part assureur en attente.</p>}
          {data.pending.map((p) => (
            <div key={p.insurer_id} className="flex flex-wrap items-center gap-2 border-t border-line pt-2 text-sm">
              <span className="font-medium">{p.insurer}</span>
              <span className="text-muted">
                {p.count} factures · {money(p.amount)} · depuis le {formatDate(p.oldest, "fr")}
              </span>
              {data.can_act && (
                <span className="ml-auto">
                  <AddonButton
                    path="/hospital_insurance_billing/claims"
                    page={page}
                    label="Créer le bordereau"
                    ok="Bordereau créé."
                    fields={{ entity: eid, insurer: p.insurer_id }}
                  />
                </span>
              )}
            </div>
          ))}
        </section>
        <section className="card flex flex-col gap-1 p-4">
          <h2 className="font-semibold">Bordereaux</h2>
          {data.items.length === 0 && <p className="text-sm text-muted">Aucun bordereau.</p>}
          {data.items.map((c) => (
            <Link
              key={c.id}
              href={`/hospital/claims/${c.id}`}
              className="flex flex-wrap gap-2 border-t border-line py-1.5 text-sm hover:bg-gray-50 dark:hover:bg-gray-900"
            >
              <span className="font-medium text-brand">{c.number}</span>
              <span>{c.insurer}</span>
              <span className="ml-auto text-muted">
                {money(c.total)} · {c.state_label}
                {c.state === "settled" && Number(c.rejected) > 0 && (
                  <span className="text-danger"> · rejeté {money(c.rejected)}</span>
                )}
              </span>
            </Link>
          ))}
        </section>
        {data.rejections.length > 0 && (
          <section className="card flex flex-col gap-1 p-4">
            <h2 className="font-semibold">Rejets à traiter</h2>
            {data.rejections.map((r) => (
              <p key={`${r.claim}-${r.invoice}`} className="border-t border-line pt-1 text-sm">
                {r.invoice} · {r.label} · <span className="text-danger">{r.reason}</span>
                <span className="text-muted"> · reste dû {money(r.balance)}</span>
              </p>
            ))}
          </section>
        )}
      </div>
    </>
  );
}
