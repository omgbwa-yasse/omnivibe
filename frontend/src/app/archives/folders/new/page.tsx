import type { Metadata } from "next";
import Link from "next/link";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { filingPlan, request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { createFolder } from "../../metadata-actions";
import { MetadataInputs, type MetaField } from "../../metadata-inputs";
import type { TypeRow } from "../types";

export const metadata: Metadata = { title: "Nouveau dossier — Archivage" };

/** Create a folder: choose its type first, the form then shows that type's metadata. */
export default async function NewFolderPage({
  searchParams,
}: {
  searchParams: Promise<{ type?: string; parent?: string }>;
}) {
  const sp = await searchParams;
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new Error("Aucune entité")} />;
  let types: TypeRow[],
    fields: MetaField[] = [];
  let nodes: { value: string; label: string }[];
  let producers: { data: { id: number; name: string; code: string }[]; default_id: number | null } = {
    data: [],
    default_id: null,
  };
  try {
    const [t, plan, prod] = await Promise.all([
      request<{ data: (TypeRow & { default_node_id: number | null })[] }>(
        "GET",
        `/archives/metadata/types?entity=${entity.id}&kind=folder`,
      ),
      filingPlan(entity.id),
      request<typeof producers>("GET", `/archives/producers?entity=${entity.id}`),
    ]);
    producers = prod;
    types = t.data.filter((x) => x.is_active);
    nodes = plan.filter((n) => n.is_active).map((n) => ({ value: String(n.id), label: `${n.code} ${n.title}` }));
    if (sp.type)
      fields = (await request<{ data: MetaField[] }>("GET", `/archives/metadata/types/${sp.type}/form`)).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const chosen = types.find((t) => String(t.id) === sp.type);
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Archivage", href: "/archives" },
          { label: "Dossiers", href: "/archives/folders" },
          { label: "Nouveau dossier" },
        ]}
      />
      <div className="mx-auto max-w-3xl space-y-4 p-4">
        <section className="card p-4">
          <h2 className="mb-2 font-semibold">1. Type de dossier</h2>
          <ul className="flex flex-wrap gap-2">
            {types.map((t) => (
              <li key={t.id}>
                <Link
                  href={`/archives/folders/new?type=${t.id}${sp.parent ? `&parent=${sp.parent}` : ""}`}
                  aria-current={chosen?.id === t.id ? "true" : undefined}
                  className={chosen?.id === t.id ? "btn-primary" : "btn-secondary"}
                >
                  {t.name}
                </Link>
              </li>
            ))}
          </ul>
        </section>
        {chosen && (
          <section className="card p-4">
            <h2 className="mb-3 font-semibold">2. {chosen.name}</h2>
            <SubmitForm action={createFolder} label="Créer le dossier" inline className="space-y-3">
              <input type="hidden" name="entity_id" value={entity.id} />
              <input type="hidden" name="type_id" value={chosen.id} />
              {sp.parent && <input type="hidden" name="parent_id" value={sp.parent} />}
              <Field name="title" label="Intitulé du dossier" required />
              <Select
                name="node_id"
                label="Rubrique du plan de classement"
                options={[{ value: "", label: "Rubrique par défaut du type" }, ...nodes]}
              />
              <Select
                name="producer_id"
                label="Producteur (service)"
                defaultValue={producers.default_id ? String(producers.default_id) : ""}
                options={[
                  { value: "", label: "Mon service" },
                  ...producers.data.map((u) => ({
                    value: String(u.id),
                    label: u.code ? `${u.code} · ${u.name}` : u.name,
                  })),
                ]}
              />
              <MetadataInputs fields={fields} />
            </SubmitForm>
          </section>
        )}
      </div>
    </>
  );
}
