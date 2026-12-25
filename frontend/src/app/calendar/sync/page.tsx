import type { Metadata } from "next";
import { CalendarSync } from "lucide-react";

import { AddonButton } from "@/components/addon-button";
import { Badge } from "@/components/badge";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { CopyLink } from "../../payments/[id]/copy-link";
import { connectCalendar } from "./actions";

export const metadata: Metadata = { title: "Synchronisation des agendas" };

type Data = {
  provider: string;
  provider_label: string;
  feed_url: string;
  link: null | {
    provider: string;
    provider_label: string;
    active: boolean;
    account: string;
    last_sync: string | null;
    error: string;
    paired: number;
  };
  demo_events: { id: number; title: string; start: string; end: string; cancelled: boolean }[];
};

const ERRORS: Record<string, string> = {
  refus: "Vous avez refusé l'accès à votre agenda.",
  autorisation: "L'autorisation n'a pas abouti : recommencez.",
  connexion: "Impossible de relier l'agenda (clés manquantes sur le serveur ?).",
};
const PAGE = "/calendar/sync";

/** Add-on calendar_sync: link Google / Outlook, two-way sync, private ICS address. */
export default async function CalendarSyncPage({
  searchParams,
}: {
  searchParams: Promise<{ error?: string; connected?: string }>;
}) {
  const { error, connected } = await searchParams;
  let d: Data;
  let entity: number;
  try {
    const e = await currentEntity();
    if (!e) throw new NoEntity();
    entity = e.id;
    d = await request("GET", `/calendar_sync/overview?entity=${e.id}`);
  } catch (err) {
    return <ApiErrorState error={err} />;
  }
  const when = new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" });
  const link = d.link;
  return (
    <>
      <ControlPanel crumbs={[{ label: "Calendrier", href: "/calendar" }, { label: "Synchronisation" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="flex items-center gap-2 text-xl font-semibold">
          <CalendarSync size={20} aria-hidden /> Synchronisation des agendas
        </h1>
        {error && (
          <p role="alert" className="text-sm text-danger">
            {ERRORS[error] ?? "Erreur."}
          </p>
        )}
        {connected && link?.active && <p className="text-sm text-success">Agenda relié.</p>}
        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-medium">Agenda externe</h2>
          {!link || !link.active ? (
            <>
              <p className="text-sm text-muted">
                Reliez votre agenda {d.provider_label} : vos événements Omni y apparaissent, et ce que vous y notez
                arrive dans votre agenda personnel Omni.
              </p>
              <form action={connectCalendar}>
                <button type="submit" className="btn-primary">
                  Relier {d.provider_label}
                </button>
              </form>
            </>
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{link.provider_label}</span>
                {link.account && <span className="text-sm text-muted">{link.account}</span>}
                <span className="flex-1" />
                {link.error ? <Badge tone="danger">En erreur</Badge> : <Badge tone="success">Relié</Badge>}
              </div>
              <p className="text-sm text-muted">
                {link.paired} événement(s) en commun
                {link.last_sync ? ` · dernière synchronisation le ${when.format(new Date(link.last_sync))}` : ""}. La
                synchronisation repasse toute seule toutes les 10 minutes.
              </p>
              {link.error && <p className="text-sm text-danger">{link.error}</p>}
              <div className="flex flex-wrap gap-2">
                <AddonButton
                  path="/calendar_sync/sync"
                  page={PAGE}
                  fields={{ entity }}
                  label="Synchroniser maintenant"
                  ok="Agendas synchronisés."
                  primary
                />
                <AddonButton
                  path="/calendar_sync/disconnect"
                  page={PAGE}
                  fields={{ entity }}
                  label="Délier"
                  ok="Agenda délié."
                />
              </div>
            </>
          )}
        </section>
        {link?.provider === "demo" && link.active && (
          <section className="card flex flex-col gap-2 p-4">
            <h2 className="font-medium">Agenda externe simulé</h2>
            <p className="text-sm text-muted">
              Ce que vous ajoutez ici joue le rôle d&apos;un événement noté dans Google Agenda.
            </p>
            <AddonButton
              path="/calendar_sync/demo"
              page={PAGE}
              fields={{ entity }}
              label="Ajouter dans l'agenda externe"
              ok="Ajouté."
            >
              <label className="flex items-center gap-1 text-sm">
                Titre <input name="title" required className="input w-48" defaultValue="Rendez-vous chez le dentiste" />
              </label>
              <label className="flex items-center gap-1 text-sm">
                Dans <input name="in_days" type="number" min={0} max={60} defaultValue={2} className="input w-16" />{" "}
                jour(s)
              </label>
            </AddonButton>
            <ul className="text-sm">
              {d.demo_events.map((x) => (
                <li key={x.id} className="flex flex-wrap items-center gap-2 border-t border-border py-1">
                  <span className={x.cancelled ? "line-through text-muted" : ""}>{x.title}</span>
                  <span className="text-muted">{when.format(new Date(x.start))}</span>
                  <span className="flex-1" />
                  {!x.cancelled && (
                    <AddonButton
                      path="/calendar_sync/demo"
                      page={PAGE}
                      fields={{ entity, cancel: x.id }}
                      label="Supprimer"
                      ok="Supprimé."
                    />
                  )}
                </li>
              ))}
            </ul>
          </section>
        )}
        <section className="card flex flex-col gap-2 p-4">
          <h2 className="font-medium">S&apos;abonner depuis un téléphone (lecture seule)</h2>
          <p className="text-sm text-muted">
            Collez cette adresse privée dans votre application d&apos;agenda (« Ajouter un agenda par URL »). Ne la
            partagez pas : elle donne à lire votre agenda.
          </p>
          <CopyLink url={d.feed_url} label="Adresse ICS privée" />
          <AddonButton
            path="/calendar_sync/feed/new"
            page={PAGE}
            fields={{ entity }}
            label="Changer l'adresse"
            ok="Nouvelle adresse créée ; l'ancienne ne marche plus."
          />
        </section>
      </div>
    </>
  );
}
