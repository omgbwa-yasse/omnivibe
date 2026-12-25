import type { Metadata } from "next";
import Link from "next/link";
import { Plug } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Connecteurs" };

type Call = {
  id: number;
  at: string;
  provider: string;
  direction: "in" | "out";
  operation: string;
  status: "ok" | "error";
  duration_ms: number;
  detail: string;
  error: string;
};
type Item = {
  name: string;
  label: string;
  href: string;
  provider: string;
  provider_label: string;
  demo: boolean;
  missing: string[];
  providers: { code: string; label: string }[];
  errors_24h: number;
  last: Call | null;
};

/** Add-on connectors: every link to an outside service of the entity, its provider, missing keys and journal. */
export default async function ConnectorsPage({ searchParams }: { searchParams: Promise<{ log?: string }> }) {
  const { log } = await searchParams;
  let items: Item[];
  let entityId: number;
  let calls: Call[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    items = (await request<{ items: Item[] }>("GET", `/connectors?entity=${entity.id}`)).items;
    if (log && items.some((i) => i.name === log)) {
      calls = (await request<{ items: Call[] }>("GET", `/connectors/${log}/log?entity=${entity.id}`)).items;
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "medium" });
  return (
    <>
      <ControlPanel crumbs={[{ label: "Paramètres", href: "/settings" }, { label: "Connecteurs" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Plug size={20} aria-hidden /> Connecteurs
        </h1>
        <p className="text-sm text-muted">
          Les liaisons d&apos;Omni avec des services extérieurs. Le fournisseur se choisit dans les paramètres de
          l&apos;add-on ; les clés restent dans l&apos;environnement du serveur et ne sont jamais affichées.
        </p>
        {items.length === 0 && <p className="text-muted">Aucun connecteur installé pour cette entité.</p>}
        <ul className="flex flex-col gap-3">
          {items.map((c) => (
            <li key={c.name} className="card flex flex-col gap-2 p-4">
              <div className="flex flex-wrap items-center gap-2">
                {c.href ? (
                  <Link href={c.href} className="font-medium hover:underline">
                    {c.label}
                  </Link>
                ) : (
                  <span className="font-medium">{c.label}</span>
                )}
                <span className="text-sm text-muted">{c.provider_label}</span>
                <span className="flex-1" />
                {c.demo ? (
                  <Badge tone="info">Démonstration</Badge>
                ) : c.missing.length ? (
                  <Badge tone="danger">Clés manquantes</Badge>
                ) : (
                  <Badge tone="success">Configuré</Badge>
                )}
              </div>
              {c.missing.length > 0 && (
                <p className="text-sm text-danger">
                  À renseigner sur le serveur : <span className="font-mono">{c.missing.join(", ")}</span>
                </p>
              )}
              <p className="text-sm text-muted">
                {c.last
                  ? `Dernier appel le ${when.format(new Date(c.last.at))} : ${c.last.operation}, ${c.last.status === "ok" ? "réussi" : "en erreur"}`
                  : "Aucun appel pour l'instant."}
                {c.errors_24h > 0 && <strong className="text-danger"> · {c.errors_24h} erreur(s) en 24 h</strong>}
              </p>
              <div className="flex flex-wrap items-center gap-3">
                <AddonButton
                  path={`/connectors/${c.name}/test`}
                  page="/connectors"
                  fields={{ entity: entityId }}
                  label="Tester la connexion"
                  ok="Connexion réussie."
                />
                <Link href={log === c.name ? "/connectors" : `/connectors?log=${c.name}`} className="text-sm underline">
                  {log === c.name ? "Masquer le journal" : "Voir le journal"}
                </Link>
              </div>
              {log === c.name && (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-muted">
                      <th className="py-1">Date</th>
                      <th>Opération</th>
                      <th>Fournisseur</th>
                      <th>Durée</th>
                      <th>Résultat</th>
                    </tr>
                  </thead>
                  <tbody>
                    {calls.map((k) => (
                      <tr key={k.id} className="border-t border-border align-top">
                        <td className="py-1 whitespace-nowrap">{when.format(new Date(k.at))}</td>
                        <td>
                          {k.direction === "in" ? "← " : "→ "}
                          {k.operation}
                        </td>
                        <td>{k.provider}</td>
                        <td>{k.duration_ms} ms</td>
                        <td className={k.status === "ok" ? "" : "text-danger"}>
                          {k.status === "ok" ? k.detail || "Réussi" : k.error}
                        </td>
                      </tr>
                    ))}
                    {calls.length === 0 && (
                      <tr>
                        <td colSpan={5} className="py-2 text-muted">
                          Journal vide.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
