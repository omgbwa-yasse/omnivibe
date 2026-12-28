import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { formatDate } from "@/lib/labels";

export const metadata: Metadata = { title: "Mon espace" };

type Field = {
  field: string;
  label: string;
  value: string;
  choices: { value: string; label: string }[] | null;
  pending: boolean;
};
type Req = {
  id: number;
  label: string;
  new_value: string;
  state: string;
  state_label: string;
  reason: string;
  created_at: string;
};
type File = {
  employee: {
    number: string;
    name: string;
    status_label: string;
    job: string;
    unit: string;
    hired_on: string | null;
    work_email: string;
    work_phone: string;
  } | null;
  contract?: { type: string; starts_on: string; ends_on: string | null; status: string } | null;
  fields?: Field[];
  requests?: Req[];
};

const day = (d: string | null | undefined) => formatDate(d, "fr");

/** Add-on hr_self_service: the employee's own file, change requests, links to payslips and leave. */
export default async function MyFilePage() {
  let data: File;
  let entityId: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    data = await request<File>("GET", `/hr_self_service/me?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const e = data.employee;
  return (
    <>
      <ControlPanel crumbs={[{ label: "Mon espace" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Mon espace</h1>
        {!e ? (
          <p className="text-muted">Aucun dossier salarié n&apos;est lié à votre compte. Adressez-vous aux RH.</p>
        ) : (
          <>
            <section className="card grid gap-1 p-4 text-sm sm:grid-cols-[10rem_1fr]">
              <span className="text-muted">Nom</span>
              <span className="font-medium">{e.name}</span>
              <span className="text-muted">Matricule</span>
              <span>{e.number}</span>
              <span className="text-muted">Poste</span>
              <span>
                {e.job || "—"}
                {e.unit && ` · ${e.unit}`}
              </span>
              <span className="text-muted">Entrée</span>
              <span>{day(e.hired_on)}</span>
              {data.contract && (
                <>
                  <span className="text-muted">Contrat</span>
                  <span>
                    {data.contract.type} depuis le {day(data.contract.starts_on)}
                    {data.contract.ends_on && ` jusqu'au ${day(data.contract.ends_on)}`}
                  </span>
                </>
              )}
              <span className="text-muted">Statut</span>
              <span>{e.status_label}</span>
            </section>
            <div className="flex flex-wrap gap-2">
              <Link href="/payroll" className="btn-secondary">
                Mes bulletins
              </Link>
              <Link href="/attendance" className="btn-secondary">
                Mes congés et pointages
              </Link>
              <AddonLink addon="payroll_portal" href="/me/payslips" label="Télécharger mes bulletins" />
              <AddonLink addon="attendance_geofence" href="/me/punch" label="Pointer depuis mon téléphone" />
            </div>
            <section className="card flex flex-col gap-2 p-4">
              <h2 className="font-semibold">Mes coordonnées</h2>
              <p className="text-xs text-muted">
                Les changements bancaires sont vérifiés par les RH avant d&apos;être appliqués.
              </p>
              {(data.fields ?? []).map((f) => (
                <details key={f.field} className="border-t border-line pt-2">
                  <summary className="cursor-pointer text-sm">
                    <span className="text-muted">{f.label} :</span> {f.value || "—"}
                    {f.pending && <span className="text-warning"> · demande en attente</span>}
                  </summary>
                  {!f.pending && (
                    <div className="pt-2">
                      <AddonButton
                        path="/hr_self_service/requests"
                        page="/me"
                        label="Demander le changement"
                        ok="Demande enregistrée."
                        fields={{ entity: entityId, field: f.field }}
                      >
                        <label className="sr-only" htmlFor={`v-${f.field}`}>
                          Nouvelle valeur
                        </label>
                        {f.choices ? (
                          <select id={`v-${f.field}`} name="value" className="input w-auto">
                            {f.choices.map((c) => (
                              <option key={c.value} value={c.value}>
                                {c.label}
                              </option>
                            ))}
                          </select>
                        ) : (
                          <input id={`v-${f.field}`} name="value" className="input min-w-0 flex-1" required />
                        )}
                      </AddonButton>
                    </div>
                  )}
                </details>
              ))}
            </section>
            {(data.requests ?? []).length > 0 && (
              <section className="card flex flex-col gap-1 p-4">
                <h2 className="font-semibold">Mes demandes</h2>
                {(data.requests ?? []).map((r) => (
                  <div key={r.id} className="flex flex-wrap items-baseline gap-2 border-t border-line pt-1 text-sm">
                    <span>{r.label}</span>
                    <span className="text-muted">{r.new_value}</span>
                    <span className="ml-auto">{r.state_label}</span>
                    {r.reason && <span className="w-full text-xs text-muted">Motif : {r.reason}</span>}
                    {r.state === "pending" && (
                      <AddonButton
                        path={`/hr_self_service/requests/${r.id}/decide`}
                        page="/me"
                        label="Annuler"
                        fields={{ decision: "cancel" }}
                      />
                    )}
                  </div>
                ))}
              </section>
            )}
          </>
        )}
      </div>
    </>
  );
}
