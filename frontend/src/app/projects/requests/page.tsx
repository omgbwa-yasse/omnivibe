import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { decideRequest, scoreRequest, submitRequest } from "../pmo-actions";

type Req = {
  id: number;
  title: string;
  need: string;
  requester: string;
  estimated_budget: string;
  wished_start: string | null;
  wished_end: string | null;
  value: number | null;
  urgency: number | null;
  alignment: number | null;
  risk: number | null;
  score: number | null;
  status: string;
  status_label: string;
  decision_note: string;
  decided_by: string;
  project_id: string | null;
  created_at: string;
};

export const metadata: Metadata = { title: "Demandes de projet" };

const SCALE = [1, 2, 3, 4, 5].map((v) => ({ value: v, label: String(v) }));
const CRITERIA = [
  ["value", "Valeur attendue"],
  ["urgency", "Urgence"],
  ["alignment", "Alignement stratégique"],
  ["risk", "Risque (5 = faible)"],
] as const;
const TONE: Record<string, string> = {
  submitted: "bg-warning-subtle text-warning-text",
  approved: "bg-success-subtle text-success-text",
  rejected: "bg-danger-subtle text-danger-text",
};

/** Add-on projects_intake — project ideas submitted by anyone, scored and decided by the PMO. */
export default async function RequestsPage() {
  const { intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error="No entity" />;
  let d: { can_decide: boolean; data: Req[] };
  try {
    d = await request("GET", `/projects_intake/requests?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: "XAF", maximumFractionDigits: 0 }).format(Number(v));
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Projets", href: "/projects" }, { label: "Demandes de projet" }]}
        actions={
          <SubmitForm action={submitRequest} label="Proposer un projet">
            <input type="hidden" name="entity" value={entity.id} />
            <Field name="title" label="Intitulé du projet" required />
            <TextArea name="need" label="Besoin et bénéfices attendus" rows={4} required />
            <Field name="estimated_budget" type="number" min={0} label="Budget estimé (XAF)" />
            <Field name="wished_start" type="date" label="Début souhaité" />
            <Field name="wished_end" type="date" label="Fin souhaitée" />
          </SubmitForm>
        }
      />
      <div className="mx-auto max-w-[1100px] p-4">
        <p className="mb-4 text-sm text-muted">
          {d.can_decide
            ? "Notez chaque demande sur 4 critères (total sur 20), puis approuvez-la — le projet est créé en brouillon — ou refusez-la avec un motif."
            : "Vos demandes et leur décision. Le PMO les note puis les approuve ou les refuse."}
        </p>
        {d.data.length === 0 ? (
          <EmptyState title="Aucune demande de projet." />
        ) : (
          <ul className="flex flex-col gap-3">
            {d.data.map((r) => (
              <li key={r.id} className="card p-4">
                <div className="flex flex-wrap items-start gap-3">
                  <div className="min-w-0 flex-1">
                    <h2 className="font-semibold">{r.title}</h2>
                    <p className="text-xs text-muted">
                      {r.requester} · {r.created_at.slice(0, 10)} · budget estimé {money(r.estimated_budget)}
                      {r.wished_start && ` · du ${r.wished_start}`}
                      {r.wished_end && ` au ${r.wished_end}`}
                    </p>
                    <p className="mt-1 line-clamp-3 whitespace-pre-wrap text-sm">{r.need}</p>
                  </div>
                  <div className="text-end">
                    <span className={`rounded px-2 py-0.5 text-xs font-semibold ${TONE[r.status] ?? ""}`}>
                      {r.status_label}
                    </span>
                    <p className="mt-1 text-2xl font-semibold tabular-nums">
                      {r.score ?? "—"}
                      <span className="text-sm text-muted">/20</span>
                    </p>
                  </div>
                </div>
                <dl className="mt-2 grid grid-cols-2 gap-x-4 text-sm sm:grid-cols-4">
                  {CRITERIA.map(([k, label]) => (
                    <div key={k}>
                      <dt>{label}</dt>
                      <dd className="tabular-nums">{r[k] ?? "—"}</dd>
                    </div>
                  ))}
                </dl>
                {r.decision_note && (
                  <p className="mt-2 text-sm">
                    Décision de {r.decided_by} : {r.decision_note}
                  </p>
                )}
                {r.project_id && (
                  <Link
                    href={`/projects/${r.project_id}`}
                    className="mt-2 inline-block text-sm text-brand hover:underline"
                  >
                    Ouvrir le projet créé
                  </Link>
                )}
                {d.can_decide && r.status === "submitted" && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <SubmitForm action={scoreRequest} label="Noter" tone="secondary">
                      <input type="hidden" name="id" value={r.id} />
                      {CRITERIA.map(([k, label]) => (
                        <Select key={k} name={k} label={label} options={SCALE} defaultValue={r[k] ?? 3} />
                      ))}
                    </SubmitForm>
                    <SubmitForm action={decideRequest} label="Approuver" inline confirm={false}>
                      <input type="hidden" name="id" value={r.id} />
                      <input type="hidden" name="decision" value="approve" />
                    </SubmitForm>
                    <SubmitForm action={decideRequest} label="Refuser" tone="secondary">
                      <input type="hidden" name="id" value={r.id} />
                      <input type="hidden" name="decision" value="reject" />
                      <TextArea name="note" label="Motif du refus" rows={3} required />
                    </SubmitForm>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  );
}
