import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Accueil des rendez-vous" };

type Row = {
  id: string;
  time: string;
  service: string;
  provider: string;
  contact: string;
  state: string;
  state_label: string;
  notes: string;
  patient: { id: string; number: string } | null;
  encounter: { id: string; number: string; status: string } | null;
};

/** Add-on hospital_appointments: today's appointments; the arrival opens the consultation. */
export default async function ReceptionPage({ searchParams }: { searchParams: Promise<{ date?: string }> }) {
  const { date } = await searchParams;
  let data: { date: string; items: Row[]; can_check_in: boolean };
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const q = date && /^\d{4}-\d{2}-\d{2}$/.test(date) ? `&date=${date}` : "";
    data = await request("GET", `/hospital_appointments/day?entity=${entity.id}${q}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = `/hospital/reception?date=${data.date}`;
  return (
    <>
      <ControlPanel crumbs={[{ label: "Hôpital", href: "/apps/hospital" }, { label: "Accueil des rendez-vous" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-xl font-semibold">Rendez-vous du {formatDate(data.date, "fr")}</h1>
          <form className="ml-auto flex gap-1">
            <label htmlFor="date" className="sr-only">
              Jour
            </label>
            <input id="date" name="date" type="date" defaultValue={data.date} className="input w-auto" />
            <button className="btn-secondary">Voir</button>
          </form>
        </div>
        {data.items.length === 0 && <p className="text-muted">Aucun rendez-vous ce jour.</p>}
        <ul className="flex flex-col gap-2">
          {data.items.map((r) => (
            <li key={r.id} className="card flex flex-wrap items-center gap-x-3 gap-y-1 p-3 text-sm">
              <span className="w-12 font-mono font-medium">{r.time}</span>
              <span className="min-w-40 flex-1">
                <span className="font-medium">{r.contact}</span>
                {r.patient ? (
                  <span className="text-muted"> · {r.patient.number}</span>
                ) : (
                  <span className="text-warning"> · sans dossier patient</span>
                )}
                <span className="block text-xs text-muted">
                  {r.service} · {r.provider}
                  {r.notes && ` · ${r.notes}`}
                </span>
              </span>
              {r.encounter ? (
                <Link href={`/apps/hospital/encounters/${r.encounter.id}`} className="text-brand underline">
                  Consultation {r.encounter.number}
                </Link>
              ) : r.state === "booked" || r.state === "confirmed" ? (
                data.can_check_in &&
                (r.patient ? (
                  <AddonButton
                    path={`/hospital_appointments/appointments/${r.id}/check_in`}
                    page={page}
                    label="Patient arrivé"
                    ok="Consultation ouverte."
                    primary
                  />
                ) : (
                  <Link href="/apps/hospital/patients" className="btn-secondary">
                    Créer le dossier
                  </Link>
                ))
              ) : (
                <span className="text-muted">{r.state_label}</span>
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
