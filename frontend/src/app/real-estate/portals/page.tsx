import type { Metadata } from "next";
import { Building2 } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { API_URL, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Portails immobiliers" };

type Portal = {
  id: number;
  name: string;
  format: "trovit" | "json";
  kinds: string;
  active: boolean;
  pulls: number;
  last_pull: string | null;
  listings: number;
  leads: number;
  feed: string | null;
  inbox: string | null;
};
type Data = {
  provider: string;
  manager: boolean;
  listing_url: string;
  published: number;
  portals: Portal[];
  leads: {
    id: number;
    portal: string;
    name: string;
    phone: string;
    email: string;
    listing: string;
    lead: number | null;
    message: string;
    at: string;
  }[];
};

const PAGE = "/real-estate/portals";

/** Add-on real_estate_portals: feeds of the published listings and the portals' contact requests. */
export default async function PortalsPage() {
  let data: Data;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    data = await request("GET", `/real_estate_portals/overview?entity=${entity}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  const base = API_URL.replace(/\/api\/v1$/, "");
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Agence immobilière", href: "/apps/real_estate_agency" },
          { label: "Portails" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Building2 size={20} aria-hidden /> Portails immobiliers
        </h1>
        <p className="text-sm text-muted">
          {data.published} bien(s) publié(s) sous mandat actif. Chaque portail lit son flux à son rythme, et ses
          demandes de contact arrivent comme pistes.
          {!data.listing_url &&
            " Indiquez l'adresse de vos annonces dans les paramètres (P02) pour que les portails renvoient vers votre site."}
        </p>
        {data.portals.length === 0 && <p className="text-muted">Aucun portail déclaré.</p>}
        {data.portals.map((p) => (
          <div key={p.id} className="card flex flex-col gap-2 p-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{p.name}</span>
              <span className="text-sm text-muted">
                {p.format === "json" ? "JSON" : "XML (Trovit)"} · {p.kinds.includes("sale") ? "ventes" : ""}
                {p.kinds === "sale,rental" ? " et " : ""}
                {p.kinds.includes("rental") ? "locations" : ""} · {p.listings} annonce(s) · lu {p.pulls} fois
                {p.last_pull ? `, dernière fois le ${when.format(new Date(p.last_pull))}` : ""} · {p.leads} demande(s)
              </span>
              <span className="flex-1" />
              <Badge tone={p.active ? "success" : "neutral"}>{p.active ? "Actif" : "Arrêté"}</Badge>
            </div>
            {p.feed && (
              <p className="break-all text-xs text-muted">
                Flux à donner au portail : <code>{base + p.feed}</code>
                <br />
                Demandes de contact (POST JSON : reference, name, email, phone, message) : <code>{base + p.inbox}</code>
              </p>
            )}
            <div className="flex flex-wrap gap-2">
              {data.provider === "demo" && data.manager && (
                <AddonButton
                  path={`/real_estate_portals/portals/${p.id}/simulate`}
                  page={PAGE}
                  fields={{ entity }}
                  label="Simuler une demande de contact"
                  ok="Demande reçue : une piste est ouverte."
                  primary
                />
              )}
              {data.manager && (
                <>
                  <AddonButton
                    path="/real_estate_portals/portals"
                    page={PAGE}
                    fields={{ entity, id: p.id, active: p.active ? "0" : "1" }}
                    label={p.active ? "Arrêter la diffusion" : "Reprendre la diffusion"}
                    ok="Enregistré."
                  />
                  <AddonButton
                    path={`/real_estate_portals/portals/${p.id}/token`}
                    page={PAGE}
                    fields={{ entity }}
                    label="Changer l'adresse privée"
                    ok="Nouvelle adresse : donnez-la au portail."
                  />
                </>
              )}
            </div>
          </div>
        ))}
        {data.manager && (
          <AddonButton
            path="/real_estate_portals/portals"
            page={PAGE}
            fields={{ entity }}
            label="Ajouter le portail"
            ok="Portail ajouté."
          >
            <label className="flex items-center gap-1 text-sm">
              Nom
              <input name="name" required className="input" placeholder="Trovit, Jumia House…" />
            </label>
            <label className="flex items-center gap-1 text-sm">
              Format
              <select name="format" className="input">
                <option value="trovit">XML (Trovit)</option>
                <option value="json">JSON</option>
              </select>
            </label>
            <label className="flex items-center gap-1 text-sm">
              Annonces
              <select name="kinds" className="input">
                <option value="sale,rental">Ventes et locations</option>
                <option value="sale">Ventes</option>
                <option value="rental">Locations</option>
              </select>
            </label>
          </AddonButton>
        )}
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Demandes reçues des portails</h2>
          {data.leads.length === 0 && <p className="text-sm text-muted">Aucune demande.</p>}
          {data.leads.map((l) => (
            <div key={l.id} className="card flex flex-col gap-1 p-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{l.name}</span>
                <span className="text-muted">
                  {[l.phone, l.email].filter(Boolean).join(" · ")} · {l.portal} · {when.format(new Date(l.at))}
                </span>
                <span className="flex-1" />
                {l.lead && (
                  <a href={`/apps/real_estate_agency/leads/${l.lead}`} className="underline">
                    Voir la piste
                  </a>
                )}
              </div>
              {l.listing && <p>Bien : {l.listing}</p>}
              {l.message && <p className="text-muted">« {l.message} »</p>}
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
