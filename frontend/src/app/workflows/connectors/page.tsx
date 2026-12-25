import type { Metadata } from "next";
import { Webhook } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { CopyLink } from "../../payments/[id]/copy-link";

export const metadata: Metadata = { title: "Connecteurs des circuits" };

type Hook = {
  id: number;
  name: string;
  code: string;
  url: string;
  signed: boolean;
  start_code: string;
  received: number;
  last: string | null;
  calls: { at: string; status: "ok" | "refused"; result: string; data: string }[];
};
type Action = {
  id: number;
  name: string;
  event: string;
  preset: string;
  host: string;
  template: string;
  active: boolean;
  signed: boolean;
  runs: {
    at: string;
    event: string;
    status: string;
    status_label: string;
    code: number | null;
    error: string;
    body: string;
  }[];
};

const PAGE = "/workflows/connectors";
const RUN_TONE: Record<string, "success" | "info" | "danger" | "warning"> = {
  done: "success",
  simulated: "info",
  failed: "danger",
  pending: "warning",
};

/** Add-on workflows_connectors: inbound webhooks and outbound actions of the automations. */
export default async function WorkflowConnectorsPage() {
  let d: { provider: string; hooks: Hook[]; actions: Action[]; events: string[] };
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    d = await request("GET", `/workflows_connectors/overview?entity=${e.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Workflows", href: "/apps/workflows" },
          { label: "Connecteurs" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-6 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Webhook size={20} aria-hidden /> Connecteurs des circuits
        </h1>
        {d.provider === "demo" && (
          <p className="text-sm text-muted">Démonstration : les actions externes sont préparées mais pas envoyées.</p>
        )}
        <section className="flex flex-col gap-3">
          <h2 className="font-medium">Webhooks reçus (déclencheurs venus de l&apos;extérieur)</h2>
          <p className="text-sm text-muted">
            Un service extérieur poste du JSON à l&apos;adresse privée : Omni publie l&apos;événement «
            workflows_connectors.received » (champ « hook » = le code), que vos déclencheurs peuvent écouter, et peut
            lancer un circuit.
          </p>
          {d.hooks.map((h) => (
            <div key={h.id} className="card flex flex-col gap-2 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{h.name}</span>
                <span className="font-mono text-sm text-muted">{h.code}</span>
                {h.signed && <Badge tone="success">Signature exigée</Badge>}
                {h.start_code && <span className="text-sm">lance le circuit {h.start_code}</span>}
                <span className="flex-1" />
                <span className="text-sm text-muted">
                  {h.received} reçu(s){h.last ? `, dernier le ${when.format(new Date(h.last))}` : ""}
                </span>
              </div>
              <CopyLink url={h.url} label={`Adresse du webhook ${h.code}`} />
              {h.calls.length > 0 && (
                <ul className="text-xs text-muted">
                  {h.calls.map((c, i) => (
                    <li key={i} className={c.status === "refused" ? "text-danger" : ""}>
                      {when.format(new Date(c.at))} — {c.result}{" "}
                      {c.status === "ok" && <span className="font-mono">{c.data}</span>}
                    </li>
                  ))}
                </ul>
              )}
              <AddonButton
                path={`/workflows_connectors/hooks/${h.id}/delete`}
                page={PAGE}
                fields={{ entity }}
                label="Supprimer"
                ok="Supprimé."
              />
            </div>
          ))}
          <AddonButton
            path="/workflows_connectors/hooks"
            page={PAGE}
            fields={{ entity }}
            label="Créer le webhook"
            ok="Webhook créé."
            primary
          >
            <label className="flex items-center gap-1 text-sm">
              Nom <input name="name" required className="input w-44" placeholder="Formulaire du site" />
            </label>
            <label className="flex items-center gap-1 text-sm">
              Code{" "}
              <input
                name="code"
                required
                pattern="[a-z0-9][a-z0-9_\-]{1,39}"
                className="input w-32"
                placeholder="site-web"
              />
            </label>
            <label className="flex items-center gap-1 text-sm">
              Circuit à lancer <input name="start_code" className="input w-28" placeholder="(facultatif)" />
            </label>
            <label className="flex items-center gap-1 text-sm">
              Secret{" "}
              <input
                name="secret"
                type="password"
                autoComplete="new-password"
                className="input w-32"
                placeholder="(facultatif)"
              />
            </label>
          </AddonButton>
        </section>
        <section className="flex flex-col gap-3">
          <h2 className="font-medium">Actions vers l&apos;extérieur</h2>
          <p className="text-sm text-muted">
            Quand l&apos;événement choisi se produit, le message est envoyé. Dans le modèle, {"{numero}"} ou{" "}
            {"{contact.email}"} sont remplacés par les valeurs de l&apos;événement.
          </p>
          {d.actions.map((a) => (
            <div key={a.id} className="card flex flex-col gap-2 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{a.name}</span>
                <span className="text-sm text-muted">
                  {a.preset} → {a.host} · sur « {a.event} »
                </span>
                <span className="flex-1" />
                {!a.active && <Badge tone="neutral">Inactive</Badge>}
              </div>
              <p className="font-mono text-xs">{a.template}</p>
              {a.runs.length > 0 && (
                <ul className="flex flex-col gap-1 text-xs">
                  {a.runs.map((r, i) => (
                    <li key={i} className="flex flex-wrap items-center gap-2">
                      <Badge tone={RUN_TONE[r.status] ?? "neutral"}>{r.status_label}</Badge>
                      <span className="text-muted">
                        {when.format(new Date(r.at))} · {r.event}
                      </span>
                      {r.error && <span className="text-danger">{r.error}</span>}
                      <span className="w-full truncate font-mono text-muted">{r.body}</span>
                    </li>
                  ))}
                </ul>
              )}
              <div className="flex flex-wrap gap-2">
                <AddonButton
                  path={`/workflows_connectors/actions/${a.id}/test`}
                  page={PAGE}
                  fields={{ entity }}
                  label="Tester"
                  ok="Message de test traité."
                />
                <AddonButton
                  path={`/workflows_connectors/actions/${a.id}/delete`}
                  page={PAGE}
                  fields={{ entity }}
                  label="Supprimer"
                  ok="Supprimée."
                />
              </div>
            </div>
          ))}
          <AddonButton
            path="/workflows_connectors/actions"
            page={PAGE}
            fields={{ entity }}
            label="Créer l'action"
            ok="Action créée."
            primary
          >
            <label className="flex items-center gap-1 text-sm">
              Nom <input name="name" required className="input w-40" placeholder="Alerte Slack" />
            </label>
            <label className="flex items-center gap-1 text-sm">
              Événement
              <input
                name="event"
                required
                list="wfc-events"
                className="input w-64"
                placeholder="sales.invoice.posted ou sales.*"
              />
              <datalist id="wfc-events">
                {d.events.map((e) => (
                  <option key={e} value={e} />
                ))}
              </datalist>
            </label>
            <label className="flex items-center gap-1 text-sm">
              Service
              <select name="preset" className="input">
                <option value="slack">Slack</option>
                <option value="teams">Microsoft Teams</option>
                <option value="google_chat">Google Chat</option>
                <option value="json">API (JSON)</option>
              </select>
            </label>
            <label className="flex items-center gap-1 text-sm">
              Adresse{" "}
              <input
                name="url"
                type="url"
                required
                className="input w-72"
                placeholder="https://hooks.slack.com/services/…"
              />
            </label>
            <label className="flex w-full items-center gap-1 text-sm">
              Message{" "}
              <input
                name="template"
                required
                className="input flex-1"
                defaultValue="Nouvel événement {event} : {number}"
              />
            </label>
          </AddonButton>
        </section>
      </div>
    </>
  );
}
