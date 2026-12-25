import type { Metadata } from "next";
import { ShieldAlert } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Listes de sanctions" };

type List = {
  code: string;
  label: string;
  wanted: boolean;
  entries: number;
  active: boolean;
  updated_on: string | null;
  last: null | { at: string; status: "ok" | "error"; error: string; added: number; removed: number };
};
type Hit = { entry_id: number; name: string; list: string; score: number };

/** Add-on aml_sanctions_feed: UN, EU and OFAC lists in the AML pack, their updates, and a name check. */
export default async function SanctionsListsPage({ searchParams }: { searchParams: Promise<{ name?: string }> }) {
  const { name = "" } = await searchParams;
  let data: { provider: string; lists: List[]; threshold: number };
  let hits: Hit[] | null = null;
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    data = await request("GET", `/aml_sanctions_feed/lists?entity=${entity.id}`);
    if (name.trim().length >= 3) {
      hits = (
        await request<{ items: Hit[] }>(
          "GET",
          `/aml_sanctions_feed/screen?entity=${entity.id}&name=${encodeURIComponent(name.trim())}`,
        )
      ).items;
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" });
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "LBC/FT", href: "/apps/compliance_aml" },
          { label: "Listes de sanctions" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <ShieldAlert size={20} aria-hidden /> Listes de sanctions
        </h1>
        <p className="text-sm text-muted">
          Mises à jour chaque nuit. Chaque transfert, opération de change et changement de bénéficiaire est comparé à
          ces listes (score de correspondance minimal : {data.threshold}).
          {data.provider === "demo" && " Source de démonstration : listes fictives."}
        </p>
        <AddonButton
          path="/aml_sanctions_feed/update"
          page="/sanctions-lists"
          fields={{ entity: entityId }}
          label="Mettre à jour maintenant"
          ok="Listes mises à jour."
          primary
        />
        <ul className="flex flex-col gap-2">
          {data.lists.map((l) => (
            <li key={l.code} className="card flex flex-col gap-1 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{l.label}</span>
                <span className="flex-1" />
                {!l.wanted ? (
                  <Badge tone="neutral">Non chargée</Badge>
                ) : l.last?.status === "error" ? (
                  <Badge tone="danger">Dernière mise à jour en échec</Badge>
                ) : l.entries ? (
                  <Badge tone="success">{l.entries.toLocaleString("fr-FR")} inscriptions</Badge>
                ) : (
                  <Badge tone="warning">Jamais chargée</Badge>
                )}
              </div>
              {l.last && (
                <p className="text-sm text-muted">
                  {when.format(new Date(l.last.at))} :{" "}
                  {l.last.status === "ok" ? `+${l.last.added} / −${l.last.removed}` : l.last.error}
                </p>
              )}
            </li>
          ))}
        </ul>
        <section className="card flex flex-col gap-2 p-4">
          <h2 className="font-medium">Vérifier un nom</h2>
          <form className="flex flex-wrap gap-2" action="/sanctions-lists">
            <label htmlFor="name" className="sr-only">
              Nom à vérifier
            </label>
            <input
              id="name"
              name="name"
              defaultValue={name}
              minLength={3}
              className="input flex-1"
              placeholder="Nom et prénom"
            />
            <button type="submit" className="btn-secondary">
              Vérifier
            </button>
          </form>
          {hits && hits.length === 0 && <p className="text-sm text-success">Aucune correspondance.</p>}
          {hits && hits.length > 0 && (
            <ul className="text-sm">
              {hits.map((h) => (
                <li key={h.entry_id} className="flex gap-2">
                  <span className="font-medium">{h.name}</span>
                  <span className="text-muted">liste {h.list.toUpperCase()}</span>
                  <span className="ml-auto text-danger">{h.score} %</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
