"use client";

import { useActionState, useState } from "react";

import { type MetaResult, accountOp, saveAccount } from "./actions";

function Feedback({ state }: { state: MetaResult }) {
  if (state.error)
    return (
      <p role="alert" className="text-sm text-danger">
        {state.error}
      </p>
    );
  if (state.ok)
    return (
      <p role="status" className="text-sm text-success">
        {state.ok}
      </p>
    );
  return null;
}

function Field({
  name,
  label,
  help,
  type = "text",
  defaultValue = "",
}: {
  name: string;
  label: string;
  help?: string;
  type?: string;
  defaultValue?: string;
}) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      {label}
      <input name={name} type={type} defaultValue={defaultValue} className="input" autoComplete="off" />
      {help && <span className="text-xs text-muted">{help}</span>}
    </label>
  );
}

export type Account = {
  id: number;
  kind: "whatsapp" | "page";
  name: string;
  provider: "demo" | "meta";
  phone_number_id: string;
  waba_id: string;
  display_phone: string;
  page_id: string;
  instagram_id: string;
  has_token: boolean;
  has_app_secret: boolean;
};

/** New account, or the settings of an existing one (secrets are write-only: empty = unchanged). */
export function AccountForm({ entity, account }: { entity: number; account?: Account }) {
  const [state, run, pending] = useActionState<MetaResult, FormData>(saveAccount, {});
  const [kind, setKind] = useState(account?.kind ?? "whatsapp");
  const [provider, setProvider] = useState(account?.provider ?? "demo");
  return (
    <form action={run} className="grid gap-3 sm:grid-cols-2" aria-busy={pending}>
      <input type="hidden" name="entity" value={entity} />
      {account && <input type="hidden" name="id" value={account.id} />}
      {!account && (
        <label className="flex flex-col gap-1 text-sm">
          Type de compte
          <select
            name="kind"
            className="input"
            value={kind}
            onChange={(e) => setKind(e.target.value as Account["kind"])}
          >
            <option value="whatsapp">Numéro WhatsApp Business</option>
            <option value="page">Page Facebook (Messenger) et Instagram</option>
          </select>
        </label>
      )}
      <Field name="name" label="Nom" defaultValue={account?.name ?? ""} />
      <label className="flex flex-col gap-1 text-sm">
        Fournisseur
        <select
          name="provider"
          className="input"
          value={provider}
          onChange={(e) => setProvider(e.target.value as Account["provider"])}
        >
          <option value="demo">Démonstration (n&apos;envoie rien)</option>
          <option value="meta">API Graph de Meta</option>
        </select>
      </label>
      {kind === "whatsapp" ? (
        <>
          <Field name="display_phone" label="Numéro affiché" defaultValue={account?.display_phone ?? ""} />
          <Field name="phone_number_id" label="Phone number ID" defaultValue={account?.phone_number_id ?? ""} />
          <Field name="waba_id" label="WABA ID" defaultValue={account?.waba_id ?? ""} />
        </>
      ) : (
        <>
          <Field name="page_id" label="Page (ID)" defaultValue={account?.page_id ?? ""} />
          <Field name="instagram_id" label="Compte Instagram (ID)" defaultValue={account?.instagram_id ?? ""} />
        </>
      )}
      {provider === "meta" && (
        <>
          <Field
            name="access_token"
            type="password"
            label={`Jeton d'accès${account?.has_token ? " (enregistré)" : ""}`}
            help="Chiffré ; vide = inchangé."
          />
          <Field
            name="app_secret"
            type="password"
            label={`Secret de l'application${account?.has_app_secret ? " (enregistré)" : ""}`}
          />
        </>
      )}
      <div className="flex items-center gap-3 sm:col-span-2">
        <button type="submit" className="btn-primary" disabled={pending}>
          {account ? "Enregistrer" : "Connecter le compte"}
        </button>
        <Feedback state={state} />
      </div>
    </form>
  );
}

/** Test, templates, and the simulator of a demonstration account. */
export function AccountOps({ id, kind, demo }: { id: number; kind: Account["kind"]; demo: boolean }) {
  const [state, run, pending] = useActionState<MetaResult, FormData>(accountOp, {});
  return (
    <div className="flex flex-col gap-2">
      <form action={run} className="flex flex-wrap gap-2" aria-busy={pending}>
        <input type="hidden" name="id" value={id} />
        <button type="submit" name="op" value="test" className="btn-secondary" disabled={pending}>
          Tester
        </button>
        {kind === "whatsapp" && (
          <button type="submit" name="op" value="sync" className="btn-secondary" disabled={pending}>
            Modèles
          </button>
        )}
        {demo && (
          <button type="submit" name="op" value="statuses" className="btn-secondary" disabled={pending}>
            Simuler la lecture
          </button>
        )}
      </form>
      {demo && (
        <details>
          <summary className="cursor-pointer text-sm">Simuler un message</summary>
          <form action={run} className="flex flex-wrap items-end gap-2 pt-2" aria-busy={pending}>
            <input type="hidden" name="id" value={id} />
            <input type="hidden" name="op" value="simulate" />
            <label className="flex flex-col gap-1 text-sm">
              Client
              <input name="name" className="input w-40" defaultValue="Client démo" />
            </label>
            <label className="flex flex-col gap-1 text-sm">
              {kind === "whatsapp" ? "Numéro" : "Identifiant Meta"}
              <input
                name="from"
                className="input w-40"
                defaultValue={kind === "whatsapp" ? "+237 677 00 00 01" : "6100000000001"}
              />
            </label>
            {kind === "page" && (
              <label className="flex flex-col gap-1 text-sm">
                Réseau
                <select name="platform" className="input w-auto">
                  <option value="">Messenger</option>
                  <option value="instagram">Instagram</option>
                </select>
              </label>
            )}
            <label className="flex min-w-48 flex-1 flex-col gap-1 text-sm">
              Message
              <input name="text" className="input" defaultValue="Bonjour, avez-vous ce produit en stock ?" />
            </label>
            <button type="submit" className="btn-secondary" disabled={pending}>
              Simuler un message reçu
            </button>
          </form>
        </details>
      )}
      <Feedback state={state} />
    </div>
  );
}
