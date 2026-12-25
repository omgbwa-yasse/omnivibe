import type { Metadata } from "next";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";

import { deleteRisk, saveRisk } from "../../pmo-actions";

type Item = {
  id: number;
  kind: string;
  kind_label: string;
  title: string;
  description: string;
  probability: number;
  impact: number;
  score: number;
  critical: boolean;
  owner_id: number | null;
  owner: string;
  response: string;
  due_date: string | null;
  status: string;
  status_label: string;
};
type Data = {
  project: { id: string; code: string; name: string };
  critical_score: number;
  can_edit: boolean;
  people: { id: number; name: string }[];
  exposure: { open: number; critical: number; issues: number };
  data: Item[];
};

export const metadata: Metadata = { title: "Risques et problèmes" };

const SCALE = [1, 2, 3, 4, 5].map((v) => ({ value: v, label: String(v) }));
const KINDS = [
  { value: "risk", label: "Risque (peut arriver)" },
  { value: "issue", label: "Problème (est arrivé)" },
];
const STATUSES = [
  { value: "open", label: "Ouvert" },
  { value: "treating", label: "En traitement" },
  { value: "closed", label: "Clos" },
];

function ItemFields({ i, d }: { i?: Item; d: Data }) {
  return (
    <>
      <input type="hidden" name="project" value={d.project.id} />
      {i && <input type="hidden" name="id" value={i.id} />}
      <Select name="kind" label="Type" options={KINDS} defaultValue={i?.kind ?? "risk"} />
      <Field name="title" label="Intitulé" required defaultValue={i?.title} />
      <TextArea name="description" label="Description" rows={3} defaultValue={i?.description} />
      <Select name="probability" label="Probabilité (1 à 5)" options={SCALE} defaultValue={i?.probability ?? 3} />
      <Select name="impact" label="Impact (1 à 5)" options={SCALE} defaultValue={i?.impact ?? 3} />
      <Select
        name="owner_id"
        label="Responsable"
        placeholder="—"
        options={d.people.map((p) => ({ value: p.id, label: p.name }))}
        defaultValue={i?.owner_id ?? ""}
      />
      <TextArea name="response" label="Plan de traitement" rows={3} defaultValue={i?.response} />
      <Field name="due_date" type="date" label="Échéance" defaultValue={i?.due_date ?? ""} />
      {i && <Select name="status" label="État" options={STATUSES} defaultValue={i.status} />}
    </>
  );
}

/** Add-on projects_raid — risks and issues register of a project (probability × impact, owner, response). */
export default async function RisksPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let d: Data;
  try {
    d = await request<Data>("GET", `/projects_raid/projects/${encodeURIComponent(id)}/items`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const color = (i: Item) =>
    i.critical
      ? "bg-danger-subtle text-danger-text"
      : i.score >= 8
        ? "bg-warning-subtle text-warning-text"
        : "bg-success-subtle text-success-text";
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Projets", href: "/projects" },
          { label: d.project.code, href: `/projects/${d.project.id}` },
          { label: "Risques et problèmes" },
        ]}
        actions={
          d.can_edit && (
            <SubmitForm action={saveRisk} label="Nouveau risque ou problème">
              <ItemFields d={d} />
            </SubmitForm>
          )
        }
      />
      <div className="mx-auto max-w-[1200px] p-4">
        <p className="mb-4 text-sm">
          <b>{d.exposure.open}</b> ouvert(s) · <b className="text-danger">{d.exposure.critical}</b> critique(s) (score ≥{" "}
          {d.critical_score}/25) · <b>{d.exposure.issues}</b> problème(s)
        </p>
        {d.data.length === 0 ? (
          <EmptyState title="Aucun risque ni problème enregistré." />
        ) : (
          <div className="overflow-x-auto rounded border border-line bg-surface">
            <table className="w-full text-sm">
              <thead className="bg-canvas text-start">
                <tr>
                  <th className="p-2 text-start">Type</th>
                  <th className="p-2 text-start">Intitulé</th>
                  <th className="p-2">Score</th>
                  <th className="p-2 text-start">Responsable</th>
                  <th className="p-2 text-start">Plan de traitement</th>
                  <th className="p-2 text-start">Échéance</th>
                  <th className="p-2 text-start">État</th>
                  {d.can_edit && <th className="p-2" />}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {d.data.map((i) => (
                  <tr key={i.id} className={i.status === "closed" ? "text-muted" : ""}>
                    <td className="p-2">{i.kind_label}</td>
                    <td className="p-2 font-medium">{i.title}</td>
                    <td className="p-2 text-center">
                      <span className={`rounded px-2 py-0.5 font-semibold tabular-nums ${color(i)}`}>
                        {i.probability}×{i.impact} = {i.score}
                      </span>
                    </td>
                    <td className="p-2">{i.owner || "—"}</td>
                    <td className="max-w-xs p-2">
                      <span className="line-clamp-2">{i.response || "—"}</span>
                    </td>
                    <td className="p-2">{i.due_date ?? "—"}</td>
                    <td className="p-2">{i.status_label}</td>
                    {d.can_edit && (
                      <td className="p-2">
                        <div className="flex gap-1">
                          <SubmitForm action={saveRisk} label="Modifier" tone="secondary">
                            <ItemFields i={i} d={d} />
                          </SubmitForm>
                          <SubmitForm action={deleteRisk} label="Supprimer" tone="secondary" inline>
                            <input type="hidden" name="id" value={i.id} />
                          </SubmitForm>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
