import type { Metadata } from "next";
import { cookies } from "next/headers";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { NETWORK, SocialTabs } from "../tabs";
import { AccountButton } from "./account-button";
import { FLASH } from "./flash";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).locale === "en" ? "Connected accounts" : "Comptes connectés" };
}

type Account = {
  ref: string;
  name: string;
  networks: string[];
  demo: boolean;
  provider: "meta" | "linkedin";
  ok: boolean;
  error: string;
  until: string | null;
  live: boolean;
};
type Provider = { key: "meta" | "linkedin"; ready: boolean; missing: string[]; can: boolean };
type Overview = { accounts: Account[]; providers: Provider[] };

const PROVIDERS = {
  meta: { fr: "Facebook et Instagram", en: "Facebook and Instagram" },
  linkedin: { fr: "LinkedIn", en: "LinkedIn" },
} as const;

/** The pages Omni publishes on: connect one by signing in at the network, or disconnect it. */
export default async function AccountsPage() {
  const { locale } = await getT();
  const en = locale === "en";
  let data: Overview;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    data = await request<Overview>("GET", `/marketing_social_publish/accounts?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const flash = (await cookies()).get(FLASH)?.value ?? "";
  const failed = flash.startsWith("!");
  const day = (iso: string) => new Date(iso).toLocaleDateString(en ? "en-GB" : "fr-FR", { dateStyle: "long" });
  const provider = (key: string) => data.providers.find((p) => p.key === key);
  const canDemo = provider("linkedin")?.can && !data.accounts.some((a) => a.provider === "linkedin" && a.demo);
  const state = (a: Account) => {
    if (!a.ok) return en ? "Authorisation lost: connect it again" : "Autorisation perdue : à reconnecter";
    if (a.until) return `${en ? "To reconnect before" : "À reconnecter avant le"} ${day(a.until)}`;
    if (!a.live) return en ? "Comments read every 15 minutes" : "Commentaires relus toutes les 15 minutes";
    return "";
  };
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Marketing", href: "/apps/marketing" },
          { label: en ? "Social networks" : "Réseaux sociaux", href: "/marketing/social" },
          { label: en ? "Connected accounts" : "Comptes connectés" },
        ]}
      />
      <SocialTabs current="accounts" en={en} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-6 p-4">
        {flash && (
          <p
            role={failed ? "alert" : "status"}
            className={`rounded border px-3 py-2 text-sm ${failed ? "border-danger text-danger-text" : "border-line"}`}
          >
            {failed ? flash.slice(1) : flash}
          </p>
        )}
        <section aria-labelledby="connected" className="flex flex-col gap-2">
          <h2 id="connected" className="font-semibold">
            {en ? "Connected accounts" : "Comptes connectés"}
          </h2>
          {data.accounts.length === 0 ? (
            <EmptyState title={en ? "No account connected yet" : "Aucun compte connecté pour le moment"} />
          ) : (
            <ul className="card divide-y divide-line">
              {data.accounts.map((a) => (
                <li key={a.ref} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                  <div className="min-w-0">
                    <p className="font-medium">{a.name}</p>
                    <p className="text-sm text-muted">
                      {a.networks.map((n) => NETWORK[n] ?? n).join(", ")}
                      {a.demo && (en ? " · demonstration, nothing is sent" : " · démonstration, rien n’est envoyé")}
                    </p>
                    {state(a) && <p className={`text-sm ${a.ok ? "text-muted" : "text-danger-text"}`}>{state(a)}</p>}
                    {a.error && <p className="text-sm text-danger-text">{a.error}</p>}
                  </div>
                  {provider(a.provider)?.can && (
                    <div className="flex items-start gap-2">
                      {!a.demo && provider(a.provider)?.ready && (!a.ok || a.until) && (
                        <AccountButton op="start" value={a.provider} label={en ? "Reconnect" : "Reconnecter"} />
                      )}
                      <AccountButton
                        op="disconnect"
                        value={a.ref}
                        label={en ? "Disconnect" : "Déconnecter"}
                        name={a.name}
                        confirm={
                          en
                            ? `Disconnect ${a.name}? Its scheduled posts will wait. Nothing is deleted.`
                            : `Déconnecter ${a.name} ? Ses publications programmées attendront. Rien n’est supprimé.`
                        }
                      />
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
        <section aria-labelledby="connect" className="flex flex-col gap-2">
          <h2 id="connect" className="font-semibold">
            {en ? "Connect an account" : "Connecter un compte"}
          </h2>
          <p className="text-sm text-muted">
            {en
              ? "You sign in at the network and choose your pages there. Omni never sees your password."
              : "Vous vous identifiez sur le réseau et y choisissez vos pages. Omni ne voit jamais votre mot de passe."}
          </p>
          <ul className="card divide-y divide-line">
            {data.providers.map((p) => (
              <li key={p.key} className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <div className="min-w-0">
                  <p className="font-medium">{PROVIDERS[p.key][en ? "en" : "fr"]}</p>
                  {!p.ready ? (
                    <p className="text-sm text-muted">
                      {en ? "Not set up on this server yet." : "Pas encore configuré sur ce serveur."}
                      {p.missing.length > 0 && (
                        <>
                          {" "}
                          {en ? "Missing:" : "Il manque :"} <code className="break-all">{p.missing.join(", ")}</code>
                        </>
                      )}
                    </p>
                  ) : (
                    !p.can && (
                      <p className="text-sm text-muted">
                        {en ? "Ask an administrator to connect it." : "Demandez à un administrateur de le connecter."}
                      </p>
                    )
                  )}
                </div>
                <div className="flex flex-wrap items-start gap-2">
                  {p.key === "linkedin" && canDemo && (
                    <AccountButton op="demo" label={en ? "Try with a demo page" : "Essayer avec une page démo"} />
                  )}
                  {p.ready && p.can && (
                    <AccountButton
                      op="start"
                      value={p.key}
                      label={en ? "Connect" : "Connecter"}
                      name={PROVIDERS[p.key][en ? "en" : "fr"]}
                      primary
                    />
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
