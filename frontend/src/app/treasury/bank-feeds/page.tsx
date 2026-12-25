import type { Metadata } from "next";
import { Landmark } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { CamtForm } from "./camt-form";

export const metadata: Metadata = { title: "Relevés bancaires automatiques" };

type Account = {
  id: string;
  name: string;
  institution: string;
  currency: string;
  number: string;
  pending: number;
  feed: null | {
    provider: string;
    external_account: string;
    active: boolean;
    last_fetch: string | null;
    last_count: number;
    error: string;
  };
};

const PAGE = "/treasury/bank-feeds";

/** Add-on treasury_bank_feeds: bank accounts linked to a feed, fetch now, CAMT.053 import. */
export default async function BankFeedsPage() {
  let data: { provider: string; accounts: Account[] };
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    data = await request("GET", `/treasury_bank_feeds/accounts?entity=${e.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  const demo = data.provider === "demo";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Trésorerie", href: "/treasury" }, { label: "Relevés automatiques" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Landmark size={20} aria-hidden /> Relevés bancaires automatiques
        </h1>
        <p className="text-sm text-muted">
          Les opérations des comptes reliés arrivent toutes les 4 heures et sont rapprochées des mouvements enregistrés.
          {demo && " Agrégateur de démonstration : les opérations sont inventées."}
        </p>
        {data.accounts.length === 0 && <p className="text-muted">Aucun compte bancaire ouvert.</p>}
        <ul className="flex flex-col gap-3">
          {data.accounts.map((a) => (
            <li key={a.id} className="card flex flex-col gap-2 p-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{a.name}</span>
                <span className="text-sm text-muted">
                  {a.institution} {a.number} · {a.currency}
                </span>
                <span className="flex-1" />
                {!a.feed ? (
                  <Badge tone="neutral">Non relié</Badge>
                ) : a.feed.error ? (
                  <Badge tone="danger">En erreur</Badge>
                ) : (
                  <Badge tone="success">Relié</Badge>
                )}
              </div>
              {a.feed && (
                <p className="text-sm text-muted">
                  {a.feed.last_fetch
                    ? `Dernier relevé le ${when.format(new Date(a.feed.last_fetch))} : ${a.feed.last_count} nouvelle(s) opération(s)`
                    : "Jamais relevé"}
                  {a.feed.error && <span className="text-danger"> · {a.feed.error}</span>}
                </p>
              )}
              {a.pending > 0 && (
                <p className="text-sm">
                  {a.pending} ligne(s) de relevé à rapprocher à la main dans la{" "}
                  <a href={`/treasury/${a.id}`} className="underline">
                    fiche du compte
                  </a>
                  .
                </p>
              )}
              <div className="flex flex-wrap items-center gap-2">
                {a.feed ? (
                  <>
                    <AddonButton
                      path={`/treasury_bank_feeds/accounts/${a.id}/fetch`}
                      page={PAGE}
                      label="Relever maintenant"
                      ok="Relevé importé."
                      primary
                    />
                    <AddonButton
                      path={`/treasury_bank_feeds/accounts/${a.id}/unlink`}
                      page={PAGE}
                      label="Délier"
                      ok="Compte délié."
                    />
                  </>
                ) : (
                  <AddonButton
                    path={`/treasury_bank_feeds/accounts/${a.id}/link`}
                    page={PAGE}
                    label="Relier au flux bancaire"
                    ok="Compte relié."
                    primary
                  >
                    {!demo && (
                      <label className="flex items-center gap-1 text-sm">
                        Identifiant chez l&apos;agrégateur
                        <input name="external_account" required className="input w-64" />
                      </label>
                    )}
                  </AddonButton>
                )}
              </div>
              <CamtForm account={a.id} />
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
