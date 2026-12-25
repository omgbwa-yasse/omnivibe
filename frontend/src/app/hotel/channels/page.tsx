import type { Metadata } from "next";
import { Globe } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Booking.com et Expedia" };

type Mapping = {
  external_room: string;
  external_rate: string;
  markup: string;
  online_rate: string;
  active: boolean;
  dirty: boolean;
  pushed_at: string | null;
  error: string;
};
type Type = { id: number; name: string; rate: string; rooms: number; tonight: number; mapping: Mapping | null };
type Booking = {
  id: number;
  channel: string;
  external_id: string;
  guest: string;
  arrival: string | null;
  departure: string | null;
  total: string | null;
  status: "queued" | "created" | "modified" | "cancelled" | "refused" | "error";
  status_label: string;
  error: string;
  reservation: string | null;
};

const TONE = {
  queued: "neutral",
  created: "success",
  modified: "info",
  cancelled: "neutral",
  refused: "danger",
  error: "danger",
} as const;
const PAGE = "/hotel/channels";

/** Add-on hotel_channel_manager: room types mapped online, availability pushed, bookings received. */
export default async function ChannelsPage() {
  let data: { provider: string; types: Type[]; bookings: Booking[] };
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    data = await request("GET", `/hotel_channel_manager/overview?entity=${e.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) => `${Number(v).toLocaleString("fr-FR")} F`;
  const day = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" });
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "short", timeStyle: "short" });
  const demo = data.provider === "demo";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Applications", href: "/" },
          { label: "Hôtel", href: "/apps/hotel" },
          { label: "Booking.com et Expedia" },
        ]}
      />
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <Globe size={20} aria-hidden /> Booking.com et Expedia
        </h1>
        <p className="text-sm text-muted">
          Les chambres libres et les prix partent vers les sites ; leurs réservations arrivent dans le planning.
          {demo && " Fournisseur de démonstration : les sites sont simulés."}
        </p>
        <AddonButton
          path="/hotel_channel_manager/sync"
          page={PAGE}
          fields={{ entity }}
          label="Synchroniser maintenant"
          ok="Disponibilités envoyées, réservations relues."
          primary
        />
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Types de chambre</h2>
          {data.types.length === 0 && <p className="text-muted">Aucun type de chambre.</p>}
          {data.types.map((t) => (
            <div key={t.id} className="card flex flex-col gap-2 p-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{t.name}</span>
                <span className="text-sm text-muted">
                  {t.rooms} chambre(s) · {t.tonight} libre(s) ce soir · {money(t.rate)} la nuit
                </span>
                <span className="flex-1" />
                {!t.mapping ? (
                  <Badge tone="neutral">Non diffusé</Badge>
                ) : t.mapping.error ? (
                  <Badge tone="danger">Envoi en échec</Badge>
                ) : t.mapping.dirty ? (
                  <Badge tone="warning">À envoyer</Badge>
                ) : (
                  <Badge tone="success">À jour en ligne</Badge>
                )}
              </div>
              {t.mapping && (
                <p className="text-sm text-muted">
                  Prix en ligne {money(t.mapping.online_rate)} (+{t.mapping.markup} %)
                  {t.mapping.pushed_at && ` · envoyé le ${when.format(new Date(t.mapping.pushed_at))}`}
                  {t.mapping.error && <span className="text-danger"> · {t.mapping.error}</span>}
                </p>
              )}
              <AddonButton
                path="/hotel_channel_manager/mapping"
                page={PAGE}
                fields={{ entity, room_type: t.id }}
                label={t.mapping ? "Enregistrer" : "Diffuser en ligne"}
                ok="Enregistré."
              >
                <label className="flex items-center gap-1 text-sm">
                  Code chez le channel manager
                  <input
                    name="external_room"
                    required
                    defaultValue={t.mapping?.external_room ?? t.name.toUpperCase()}
                    className="input w-32"
                  />
                </label>
                <label className="flex items-center gap-1 text-sm">
                  Plan tarifaire
                  <input
                    name="external_rate"
                    defaultValue={t.mapping?.external_rate ?? "STANDARD"}
                    className="input w-28"
                  />
                </label>
                <label className="flex items-center gap-1 text-sm">
                  Majoration %
                  <input
                    name="markup"
                    type="number"
                    min={-50}
                    max={100}
                    step="0.5"
                    defaultValue={t.mapping?.markup ?? "0"}
                    className="input w-20"
                  />
                </label>
              </AddonButton>
            </div>
          ))}
        </section>
        {demo && (
          <section className="card flex flex-wrap items-center gap-2 p-3">
            <span className="text-sm font-medium">Simuler une réservation :</span>
            <AddonButton
              path="/hotel_channel_manager/simulate"
              page={PAGE}
              fields={{ entity, channel: "booking" }}
              label="Booking.com"
              ok="Réservation reçue."
            />
            <AddonButton
              path="/hotel_channel_manager/simulate"
              page={PAGE}
              fields={{ entity, channel: "expedia" }}
              label="Expedia"
              ok="Réservation reçue."
            />
          </section>
        )}
        <section className="flex flex-col gap-2">
          <h2 className="font-medium">Réservations reçues</h2>
          {data.bookings.length === 0 && <p className="text-muted">Aucune réservation reçue des sites.</p>}
          <ul className="flex flex-col gap-2">
            {data.bookings.map((b) => (
              <li key={b.id} className="card flex flex-col gap-1 p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{b.channel}</span>
                  <span className="text-sm">{b.external_id}</span>
                  <span className="text-sm text-muted">{b.guest}</span>
                  <span className="flex-1" />
                  <Badge tone={TONE[b.status]}>{b.status_label}</Badge>
                </div>
                <p className="text-sm text-muted">
                  {b.arrival &&
                    b.departure &&
                    `Du ${day.format(new Date(b.arrival))} au ${day.format(new Date(b.departure))}`}
                  {b.total && ` · ${money(b.total)}`}
                  {b.reservation && ` · réservation ${b.reservation}`}
                </p>
                {b.error && <p className="text-sm text-danger">{b.error}</p>}
                {demo && (b.status === "created" || b.status === "modified") && (
                  <AddonButton
                    path="/hotel_channel_manager/simulate"
                    page={PAGE}
                    fields={{ entity, cancel: b.id }}
                    label="Simuler l'annulation par le site"
                    ok="Annulée."
                  />
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
