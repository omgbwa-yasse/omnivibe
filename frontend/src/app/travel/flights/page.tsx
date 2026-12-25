import type { Metadata } from "next";
import Link from "next/link";
import { Plane } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Vols (Amadeus)" };

type Segment = {
  carrier: string;
  number: string;
  from: string;
  to: string;
  departure: string;
  arrival: string;
  leg: number;
};
type Offer = {
  id: string;
  carrier: string;
  summary: string;
  segments: Segment[];
  seats: number | null;
  total: string;
  currency: string;
};
type Data = {
  provider: string;
  markup: number;
  files: { id: number; number: string; customer: string; destination: string; departure: string; state: string }[];
  file: {
    id: number;
    number: string;
    state: string;
    destination: string;
    departure: string;
    return: string;
    travellers: { id: string; name: string }[];
  } | null;
  search: { id: number; params: Record<string, string | number>; at: string; offers: Offer[] } | null;
  orders: {
    id: number;
    pnr: string;
    summary: string;
    total: string;
    currency: string;
    status: string;
    status_label: string;
    file: string;
  }[];
};

const PAGE = "/travel/flights";

/** Add-on travel_gds: search and book flights in Amadeus for a travel file. */
export default async function FlightsPage({ searchParams }: { searchParams: Promise<{ file?: string }> }) {
  const { file } = await searchParams;
  let data: Data;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    const q = file && /^\d+$/.test(file) ? `&file=${file}` : "";
    data = await request("GET", `/travel_gds/overview?entity=${entity}${q}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string, c: string) => `${Number(v).toLocaleString("fr-FR")} ${c === "XAF" ? "F" : c}`;
  const f = data.file;
  const page = f ? `${PAGE}?file=${f.id}` : PAGE;
  const demo = data.provider === "demo";
  const p = data.search?.params;
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Agence de voyages", href: "/apps/travel_agency" },
          { label: "Vols" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Plane size={20} aria-hidden /> Vols {demo ? "(démonstration)" : "(Amadeus)"}
        </h1>
        <p className="text-sm text-muted">
          Le vol réservé entre dans le dossier avec son PNR : coût du billet, et prix de vente avec {data.markup} % de
          frais d&apos;agence. L&apos;émission du billet reste chez votre consolidateur.
        </p>
        {data.files.length === 0 ? (
          <p className="text-muted">Aucun dossier en devis ou confirmé.</p>
        ) : (
          <nav aria-label="Dossiers" className="flex flex-wrap gap-2">
            {data.files.map((x) => (
              <Link
                key={x.id}
                href={`${PAGE}?file=${x.id}`}
                aria-current={f?.id === x.id ? "page" : undefined}
                className={`card px-3 py-1 text-sm ${f?.id === x.id ? "border-primary font-medium" : ""}`}
              >
                {x.number} · {x.customer} · {x.destination}
              </Link>
            ))}
          </nav>
        )}
        {f && (
          <section className="card flex flex-col gap-2 p-3">
            <h2 className="font-medium">
              Dossier {f.number} · {f.travellers.map((t) => t.name).join(", ")}
            </h2>
            <AddonButton
              path="/travel_gds/search"
              page={page}
              fields={{ entity, file: f.id }}
              label="Chercher les vols"
              ok="Offres reçues."
              primary
            >
              <label className="flex items-center gap-1 text-sm">
                De
                <input
                  name="origin"
                  required
                  maxLength={3}
                  defaultValue={String(p?.origin ?? "DLA")}
                  className="input w-20 uppercase"
                />
              </label>
              <label className="flex items-center gap-1 text-sm">
                À
                <input
                  name="destination"
                  required
                  maxLength={3}
                  defaultValue={String(p?.destination ?? "")}
                  placeholder="CDG"
                  className="input w-20 uppercase"
                />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Aller
                <input type="date" name="departure" required defaultValue={f.departure} className="input" />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Retour
                <input type="date" name="return" defaultValue={f.return} className="input" />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Voyageurs
                <input
                  type="number"
                  name="adults"
                  min={1}
                  max={9}
                  defaultValue={f.travellers.length}
                  className="input w-16"
                />
              </label>
            </AddonButton>
          </section>
        )}
        {f && data.search && (
          <section className="flex flex-col gap-2">
            <h2 className="font-medium">
              {data.search.offers.length} offre(s) {p?.origin} → {p?.destination}
              {p?.return ? " aller-retour" : ""}
            </h2>
            {data.search.offers.map((o) => (
              <div key={o.id} className="card flex flex-col gap-2 p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{o.carrier}</span>
                  <span className="text-sm">{o.summary}</span>
                  <span className="flex-1" />
                  <strong>{money(o.total, o.currency)}</strong>
                </div>
                <ol className="text-xs text-muted">
                  {o.segments.map((s, i) => (
                    <li key={i}>
                      {s.leg ? "Retour" : "Aller"} · {s.carrier}
                      {s.number} {s.from} → {s.to} · {s.departure.replace("T", " ").slice(0, 16)}
                    </li>
                  ))}
                </ol>
                {f.state === "quote" && (
                  <AddonButton
                    path="/travel_gds/book"
                    page={page}
                    fields={{ entity, search: data.search!.id, offer: o.id }}
                    label="Réserver ce vol"
                    ok="Vol réservé : le PNR est dans le dossier."
                  >
                    {!demo &&
                      f.travellers.map((t) => (
                        <span key={t.id} className="flex flex-wrap items-center gap-1 text-sm">
                          {t.name} :
                          <label className="flex items-center gap-1">
                            né(e) le
                            <input type="date" name={`birth_${t.id}`} required className="input" />
                          </label>
                          <select name={`gender_${t.id}`} required aria-label={`Sexe de ${t.name}`} className="input">
                            <option value="FEMALE">Femme</option>
                            <option value="MALE">Homme</option>
                          </select>
                        </span>
                      ))}
                  </AddonButton>
                )}
              </div>
            ))}
          </section>
        )}
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Vols réservés</h2>
          {data.orders.length === 0 && <p className="text-sm text-muted">Aucun.</p>}
          {data.orders.map((o) => (
            <div key={o.id} className="card flex flex-wrap items-center gap-2 p-3 text-sm">
              <span className="font-medium">PNR {o.pnr}</span>
              <span>{o.summary}</span>
              <span className="text-muted">
                {o.file} · {money(o.total, o.currency)}
              </span>
              <span className="flex-1" />
              <Badge tone={o.status === "booked" ? "success" : "neutral"}>{o.status_label}</Badge>
              {o.status === "booked" && f?.state === "quote" && (
                <AddonButton
                  path={`/travel_gds/orders/${o.id}/cancel`}
                  page={page}
                  fields={{ entity }}
                  label="Annuler"
                  ok="Vol annulé."
                />
              )}
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
