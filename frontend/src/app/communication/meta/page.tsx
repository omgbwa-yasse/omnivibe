import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { type Account, AccountForm, AccountOps } from "./forms";

export const metadata: Metadata = { title: "Comptes WhatsApp et Meta" };

type Row = Account & {
  kind_label: string;
  channel: string;
  instagram_channel: string;
  webhook_url: string;
  verify_token: string;
  verified_at: string | null;
  last_event_at: string | null;
  tested_at: string | null;
  test_ok: boolean;
  test_error: string;
  templates: number;
  approved_templates: number;
  is_active: boolean;
  via_app: boolean;
};

function State({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span className={`text-sm ${ok ? "text-success" : "text-warning"}`}>
      {ok ? "✓" : "!"} {label}
    </span>
  );
}

/** Add-on communication_meta: the connected WhatsApp numbers and Facebook pages, their webhook and their checks. */
export default async function MetaAccountsPage() {
  let items: Row[];
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    items = (await request<{ items: Row[] }>("GET", `/communication_meta/accounts?entity=${entity.id}`)).items;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Communication", href: "/apps/communication" },
          { label: "Comptes WhatsApp et Meta" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-semibold">Comptes WhatsApp et Meta</h1>
          <Link href="/communication/inbox" className="btn-secondary ml-auto">
            Boîte
          </Link>
        </div>
        <p className="text-sm text-muted">
          Les messages WhatsApp, Messenger et Instagram arrivent dans la boîte de réception.
        </p>
        {items.length === 0 && <p className="text-muted">Aucun compte connecté.</p>}
        {items.map((a) => (
          <section key={a.id} className="card flex flex-col gap-3 p-4" aria-labelledby={`acc-${a.id}`}>
            <header className="flex flex-wrap items-baseline gap-2">
              <h2 id={`acc-${a.id}`} className="font-semibold">
                {a.name}
              </h2>
              {a.provider === "demo" && <span className="rounded bg-line/50 px-1.5 text-xs">Démo</span>}
              {!a.is_active && <span className="text-sm text-warning">inactif</span>}
            </header>
            <div className="flex flex-wrap gap-4">
              <State ok={a.test_ok} label={a.test_ok ? "Connecté" : a.test_error || "Non testé"} />
              {a.provider === "meta" && (
                <State ok={!!a.verified_at} label={a.verified_at ? "Webhook vérifié" : "Webhook à vérifier"} />
              )}
              {a.kind === "whatsapp" && (
                <State ok={a.approved_templates > 0} label={`${a.approved_templates} modèle(s)`} />
              )}
            </div>
            <AccountOps id={a.id} kind={a.kind} demo={a.provider === "demo"} />
            {a.via_app ? (
              <p className="text-sm text-muted">
                Connecté en un clic.{" "}
                <Link href="/marketing/social/accounts" className="text-brand hover:underline">
                  Reconnecter ou déconnecter
                </Link>
              </p>
            ) : (
              <details>
                <summary className="cursor-pointer text-sm">Webhook et réglages</summary>
                <div className="flex flex-col gap-3 pt-3">
                  <dl className="grid gap-1 text-xs sm:grid-cols-[8rem_1fr]">
                    <dt className="text-muted">Webhook</dt>
                    <dd className="font-mono break-all">{a.webhook_url}</dd>
                    <dt className="text-muted">Jeton</dt>
                    <dd className="font-mono break-all">{a.verify_token}</dd>
                  </dl>
                  <AccountForm entity={entityId} account={a} />
                </div>
              </details>
            )}
          </section>
        ))}
        <section className="card flex flex-col gap-3 p-4" aria-labelledby="new-account">
          <h2 id="new-account" className="font-semibold">
            Connecter un compte
          </h2>
          <AccountForm entity={entityId} />
        </section>
      </div>
    </>
  );
}
