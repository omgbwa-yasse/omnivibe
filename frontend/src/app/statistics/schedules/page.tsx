import type { Metadata } from "next";

import { AddonButton } from "@/components/addon-button";
import { Select } from "@/components/form";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Envois programmés" };

type Row = {
  id: number;
  name: string;
  module: string;
  resource: string;
  fmt: string;
  frequency_label: string;
  hour: number;
  recipients: string;
  is_active: boolean;
  next_run_at: string | null;
  last_sent_at: string | null;
  last_error: string;
};

/** Add-on statistics_schedule: a statistic sent by email (CSV or Excel) every day, week or month. */
export default async function SchedulesPage({
  searchParams,
}: {
  searchParams: Promise<{ module?: string; res?: string; query?: string }>;
}) {
  const sp = await searchParams;
  let d: { data: Row[] };
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    d = await request("GET", `/statistics_schedule/schedules?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/statistics/schedules";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Statistiques", href: "/statistics" }, { label: "Envois programmés" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Envois programmés</h1>
        <p className="text-sm text-muted">
          Une statistique est recalculée à chaque envoi, avec vos droits, puis envoyée en pièce jointe aux
          destinataires. Composez-la dans Statistiques, puis « Programmer l&apos;envoi ».
        </p>
        {sp.module && sp.res && (
          <section className="card p-4">
            <h2 className="mb-2 font-semibold">
              Nouvel envoi — {sp.module} / {sp.res}
            </h2>
            <AddonButton
              path="/statistics_schedule/schedules"
              page={page}
              label="Programmer"
              ok="Envoi programmé."
              primary
              fields={{ entity: entityId, module: sp.module, resource: sp.res, query: sp.query ?? "" }}
            >
              <div className="grid w-full gap-2 sm:grid-cols-2">
                <label className="flex flex-col text-sm">
                  Nom
                  <input name="name" required className="input" placeholder="Tickets ouverts par service" />
                </label>
                <label className="flex flex-col text-sm">
                  Destinataires
                  <input name="recipients" required className="input" placeholder="dg@exemple.cm, daf@exemple.cm" />
                </label>
                <Select
                  name="frequency"
                  label="Fréquence"
                  defaultValue="weekly"
                  options={[
                    { value: "daily", label: "Chaque jour" },
                    { value: "weekly", label: "Chaque semaine (lundi)" },
                    { value: "monthly", label: "Chaque mois (le 1er)" },
                  ]}
                />
                <Select
                  name="fmt"
                  label="Format"
                  defaultValue="xlsx"
                  options={[
                    { value: "xlsx", label: "Excel" },
                    { value: "csv", label: "CSV" },
                  ]}
                />
                <label className="flex flex-col text-sm">
                  Heure d&apos;envoi
                  <input name="hour" type="number" min={0} max={23} defaultValue={7} className="input" />
                </label>
              </div>
            </AddonButton>
          </section>
        )}
        {d.data.length === 0 && <p className="text-muted">Aucun envoi programmé.</p>}
        <ul className="flex flex-col gap-2">
          {d.data.map((x) => (
            <li key={x.id} className="card flex flex-col gap-2 p-3 text-sm">
              <div className="flex flex-wrap items-baseline gap-x-3">
                <span className="flex-1 font-medium">{x.name}</span>
                <span className="text-muted">
                  {x.module} / {x.resource} · {x.fmt.toUpperCase()} · {x.frequency_label} à {x.hour} h
                </span>
                <span className={x.is_active ? "text-success" : "text-muted"}>
                  {x.is_active ? "Actif" : "Suspendu"}
                </span>
              </div>
              <p className="text-muted">
                À : {x.recipients}
                {x.next_run_at && ` · prochain envoi le ${formatDate(x.next_run_at, "fr")}`}
                {x.last_sent_at && ` · dernier le ${formatDate(x.last_sent_at, "fr")}`}
              </p>
              {x.last_error && <p className="text-danger">{x.last_error}</p>}
              <div className="flex flex-wrap gap-2">
                <AddonButton
                  path={`/statistics_schedule/schedules/${x.id}/send`}
                  page={page}
                  label="Envoyer maintenant"
                  ok="Envoyé."
                />
                <AddonButton
                  path={`/statistics_schedule/schedules/${x.id}/toggle`}
                  page={page}
                  label={x.is_active ? "Suspendre" : "Reprendre"}
                  ok="Fait."
                />
                <AddonButton
                  path={`/statistics_schedule/schedules/${x.id}/delete`}
                  page={page}
                  label="Supprimer"
                  ok="Supprimé."
                />
              </div>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
