import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Abonnements impayés" };

type Row = {
  id: number;
  contact: string;
  plan: string;
  state: string;
  state_label: string;
  invoice: string;
  date: string;
  balance: string;
  late: number;
  steps: { kind: string; level: number; ok: boolean; error: string; at: string; to: string }[];
};

/** Add-on subscriptions_dunning: unpaid subscriptions, their reminders and suspensions. */
export default async function DunningPage() {
  let data: { items: Row[]; can_run: boolean };
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    data = await request("GET", `/subscriptions_dunning/unpaid?entity=${eid}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Abonnements", href: "/apps/subscriptions" }, { label: "Impayés" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Abonnements impayés</h1>
          {data.can_run && (
            <span className="ml-auto">
              <AddonButton
                path="/subscriptions_dunning/run"
                page="/subscriptions/dunning"
                label="Relancer maintenant"
                fields={{ entity: eid }}
                ok="Relances faites."
              />
            </span>
          )}
        </div>
        <p className="text-sm text-muted">
          Les relances partent aussi chaque nuit ; la suspension tombe au délai réglé, le paiement réactive
          l&apos;abonnement.
        </p>
        {data.items.length === 0 && <p className="text-muted">Aucun abonnement impayé.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((r) => (
            <li key={r.id} className="card flex flex-col gap-1 p-3 text-sm">
              <div className="flex flex-wrap items-baseline gap-2">
                <span className="font-medium">{r.contact}</span>
                <span className="text-muted">{r.plan}</span>
                <span className={`ml-auto ${r.state === "suspended" ? "font-medium text-danger" : "text-warning"}`}>
                  {r.state_label} · {r.late} j de retard
                </span>
              </div>
              <p>
                Facture {r.invoice} du {formatDate(r.date, "fr")} · reste{" "}
                <strong>{Number(r.balance).toLocaleString("fr-FR")} XAF</strong>
              </p>
              {r.steps.length > 0 && (
                <p className="text-xs text-muted">
                  {r.steps
                    .map(
                      (s) =>
                        `${s.kind}${s.level ? ` ${s.level}` : ""} ${s.ok ? (s.to ? `→ ${s.to}` : "") : `(échec : ${s.error})`}`,
                    )
                    .join(" · ")}
                </p>
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
