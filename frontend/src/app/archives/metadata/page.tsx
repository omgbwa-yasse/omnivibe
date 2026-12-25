import type { Metadata } from "next";
import Link from "next/link";
import { FileText, FolderClosed, ListTree, Tags } from "lucide-react";

import { Field, Select, TextArea } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { filingPlan, request, type FilingNodeRow } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { saveDomain, saveField, saveType } from "../metadata-actions";

export const metadata: Metadata = { title: "Métadonnées — Archivage" };

type Domain = {
  id: number;
  code: string;
  name: string;
  description: string;
  is_system: boolean;
  types_count: number;
  values: { id: number; code: string; label: string; description: string; is_active: boolean }[];
};
type MField = {
  id: number;
  code: string;
  name: string;
  description: string;
  data_type: string;
  data_type_label: string;
  domain_id: number | null;
  domain_name: string | null;
  max_length: number | null;
  searchable: boolean;
  is_active: boolean;
  is_system: boolean;
  types_count: number;
};
type Profile = {
  field_id: number;
  field_name: string;
  mandatory: boolean;
  readonly: boolean;
  default_value: string;
  group: string;
};
type RType = {
  id: number;
  kind: "folder" | "document";
  code: string;
  name: string;
  description: string;
  code_prefix: string;
  default_node_id: number | null;
  is_active: boolean;
  is_system: boolean;
  document_type_ids: number[];
  profile: Profile[];
};

const TABS = [
  ["folder", "Types de dossiers", FolderClosed],
  ["document", "Types de documents", FileText],
  ["fields", "Métadonnées", Tags],
  ["domains", "Domaines de valeurs", ListTree],
] as const;
type Tab = (typeof TABS)[number][0];

/** Module 14 — referentials of metadata, after Shelve: types (each a value of its domain), metadata fields,
 * profiles (which fields a type carries, required or not, by group), domains of values. */
export default async function MetadataPage({ searchParams }: { searchParams: Promise<{ tab?: string }> }) {
  const sp = await searchParams;
  const tab: Tab = (TABS.find(([k]) => k === sp.tab)?.[0] ?? "folder") as Tab;
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new Error("Aucune entité")} />;
  let types: RType[], fields: MField[], dataTypes: { value: string; label: string }[], domains: Domain[];
  let plan: FilingNodeRow[];
  try {
    const q = `?entity=${entity.id}`;
    const [t, f, d, p] = await Promise.all([
      request<{ data: RType[] }>("GET", `/archives/metadata/types${q}`),
      request<{ data: MField[]; data_types: { value: string; label: string }[] }>(
        "GET",
        `/archives/metadata/fields${q}`,
      ),
      request<{ data: Domain[] }>("GET", `/archives/metadata/domains${q}`),
      filingPlan(entity.id),
    ]);
    [types, fields, dataTypes, domains, plan] = [t.data, f.data, f.data_types, d.data, p];
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const hidden = <input type="hidden" name="entity_id" value={entity.id} />;
  const nodes = [
    { value: "", label: "—" },
    ...plan.filter((n) => n.is_active).map((n) => ({ value: String(n.id), label: `${n.code} ${n.title}` })),
  ];
  const docTypes = types.filter((t) => t.kind === "document");

  const typeForm = (kind: "folder" | "document", t?: RType) => {
    const inProfile = new Map((t?.profile ?? []).map((p) => [p.field_id, p]));
    return (
      <SubmitForm
        action={saveType}
        tone={t ? "secondary" : "primary"}
        label={t ? "Modifier" : `Nouveau type de ${kind === "folder" ? "dossier" : "document"}`}
      >
        {hidden}
        {t ? <input type="hidden" name="id" value={t.id} /> : <input type="hidden" name="kind" value={kind} />}
        <Field name="name" label="Nom" required defaultValue={t?.name} />
        <Field name="code_prefix" label="Préfixe de la cote" defaultValue={t?.code_prefix} hint="Ex. DP, MP, AN" />
        <Select
          name="default_node_id"
          label="Rubrique par défaut"
          options={nodes}
          defaultValue={String(t?.default_node_id ?? "")}
        />
        <TextArea name="description" label="Description" defaultValue={t?.description} rows={2} />
        {kind === "folder" && (
          <fieldset className="w-full">
            <input type="hidden" name="doc_types_shown" value="1" />
            <legend className="mb-1 text-sm font-semibold">Types de documents acceptés (aucun coché : tous)</legend>
            <div className="flex flex-wrap gap-3 text-sm">
              {docTypes.map((d) => (
                <label key={d.id} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    name="document_type_ids"
                    value={d.id}
                    defaultChecked={t?.document_type_ids.includes(d.id)}
                  />
                  {d.name}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <fieldset className="w-full">
          <legend className="mb-1 text-sm font-semibold">Profil de métadonnées</legend>
          <div className="max-h-[45vh] overflow-y-auto rounded-md border border-line">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-surface text-left text-xs text-muted">
                <tr>
                  <th className="p-2">Métadonnée</th>
                  <th className="p-2">Obligatoire</th>
                  <th className="p-2">Lecture seule</th>
                  <th className="p-2">Groupe</th>
                  <th className="p-2">Valeur par défaut</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {fields
                  .filter((f) => f.is_active)
                  .map((f) => {
                    const p = inProfile.get(f.id);
                    return (
                      <tr key={f.id}>
                        <td className="p-2">
                          <label className="flex items-center gap-2">
                            <input type="checkbox" name="field_ids" value={f.id} defaultChecked={!!p} />
                            <span>
                              {f.name} <span className="text-xs text-muted">({f.data_type_label})</span>
                            </span>
                          </label>
                        </td>
                        <td className="p-2 text-center">
                          <input
                            type="checkbox"
                            name={`required_${f.id}`}
                            defaultChecked={p?.mandatory}
                            aria-label={`${f.name} obligatoire`}
                          />
                        </td>
                        <td className="p-2 text-center">
                          <input
                            type="checkbox"
                            name={`readonly_${f.id}`}
                            defaultChecked={p?.readonly}
                            aria-label={`${f.name} en lecture seule`}
                          />
                        </td>
                        <td className="p-2">
                          <input
                            className="input h-8"
                            name={`group_${f.id}`}
                            defaultValue={p?.group ?? (f.is_system ? "Description ISAD(G)" : "")}
                            aria-label={`Groupe de ${f.name}`}
                          />
                        </td>
                        <td className="p-2">
                          <input
                            className="input h-8"
                            name={`default_${f.id}`}
                            defaultValue={p?.default_value ?? ""}
                            aria-label={`Valeur par défaut de ${f.name}`}
                          />
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
        </fieldset>
      </SubmitForm>
    );
  };

  const fieldForm = (f?: MField) => (
    <SubmitForm action={saveField} tone={f ? "secondary" : "primary"} label={f ? "Modifier" : "Nouvelle métadonnée"}>
      {hidden}
      {f && <input type="hidden" name="id" value={f.id} />}
      <Field name="name" label="Libellé" required defaultValue={f?.name} />
      <Select name="data_type" label="Type de donnée" options={dataTypes} defaultValue={f?.data_type ?? "text"} />
      <Select
        name="domain_id"
        label="Domaine de valeurs (type Liste)"
        options={[{ value: "", label: "—" }, ...domains.map((d) => ({ value: String(d.id), label: d.name }))]}
        defaultValue={String(f?.domain_id ?? "")}
      />
      <Field name="max_length" label="Longueur maximale" type="number" min={1} defaultValue={f?.max_length ?? ""} />
      <TextArea name="description" label="Aide" defaultValue={f?.description} rows={2} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="searchable" defaultChecked={f ? f.searchable : true} /> Recherchable
      </label>
    </SubmitForm>
  );

  const domainForm = (d?: Domain) => (
    <SubmitForm action={saveDomain} tone={d ? "secondary" : "primary"} label={d ? "Modifier" : "Nouveau domaine"}>
      {hidden}
      {d && <input type="hidden" name="id" value={d.id} />}
      <Field name="name" label="Nom" required defaultValue={d?.name} />
      <Field name="description" label="Description" defaultValue={d?.description} />
      <TextArea
        name="values"
        label="Valeurs (une par ligne, « CODE | libellé » ou le libellé seul)"
        rows={8}
        defaultValue={d?.values
          .filter((v) => v.is_active)
          .map((v) => `${v.code} | ${v.label}`)
          .join("\n")}
      />
    </SubmitForm>
  );

  return (
    <>
      <ControlPanel crumbs={[{ label: "Archivage", href: "/archives" }, { label: "Métadonnées" }]} />
      <div className="mx-auto max-w-[1200px] space-y-4 p-4">
        <nav
          aria-label="Métadonnées"
          className="flex flex-wrap gap-1 rounded-lg border border-line bg-surface p-0.5 w-fit"
        >
          {TABS.map(([k, label, Icon]) => (
            <Link
              key={k}
              href={`/archives/metadata?tab=${k}`}
              aria-current={tab === k ? "page" : undefined}
              className={`flex items-center gap-1.5 rounded-md px-3 py-1 text-sm font-medium ${tab === k ? "bg-brand text-white dark:text-gray-950" : "text-muted hover:text-fg"}`}
            >
              <Icon className="size-4" aria-hidden /> {label}
            </Link>
          ))}
        </nav>

        {(tab === "folder" || tab === "document") && (
          <>
            <div className="flex">
              <span className="ms-auto">{typeForm(tab)}</span>
            </div>
            <ul className="grid gap-3 md:grid-cols-2">
              {types
                .filter((t) => t.kind === tab)
                .map((t) => {
                  const structure = t.profile.filter((p) => p.group !== "Description ISAD(G)");
                  return (
                    <li key={t.id} className="card p-4">
                      <div className="mb-1 flex items-center gap-2">
                        <h2 className="font-semibold">{t.name}</h2>
                        {t.code_prefix && <span className="font-mono text-xs text-muted">{t.code_prefix}-</span>}
                        {t.is_system && <Badge tone="neutral">Système</Badge>}
                        {!t.is_active && <Badge tone="warning">Inactif</Badge>}
                        <span className="ms-auto">{typeForm(tab, t)}</span>
                      </div>
                      {t.description && <p className="text-sm text-muted">{t.description}</p>}
                      <p className="mt-2 text-sm">
                        {structure.length ? (
                          structure.map((p, i) => (
                            <span key={p.field_id}>
                              {i > 0 && " · "}
                              {p.field_name}
                              {p.mandatory && <span className="text-danger"> *</span>}
                            </span>
                          ))
                        ) : (
                          <span className="text-muted">Aucune métadonnée de structure.</span>
                        )}
                      </p>
                      <p className="mt-1 text-xs text-muted">
                        + {t.profile.length - structure.length} champs de description ISAD(G)
                      </p>
                    </li>
                  );
                })}
            </ul>
          </>
        )}

        {tab === "fields" && (
          <>
            <div className="flex">
              <span className="ms-auto">{fieldForm()}</span>
            </div>
            <div className="card overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted">
                  <tr>
                    <th className="p-3">Libellé</th>
                    <th className="p-3">Code</th>
                    <th className="p-3">Type de donnée</th>
                    <th className="p-3">Domaine</th>
                    <th className="p-3">Types</th>
                    <th className="p-3" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {fields.map((f) => (
                    <tr key={f.id}>
                      <td className="p-3 font-medium">
                        {f.name} {f.is_system && <Badge tone="neutral">ISAD(G)</Badge>}
                      </td>
                      <td className="p-3 font-mono text-xs text-muted">{f.code}</td>
                      <td className="p-3">{f.data_type_label}</td>
                      <td className="p-3">{f.domain_name ?? "—"}</td>
                      <td className="p-3 tabular-nums">{f.types_count}</td>
                      <td className="p-3 text-end">{fieldForm(f)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {tab === "domains" && (
          <>
            <div className="flex">
              <span className="ms-auto">{domainForm()}</span>
            </div>
            <ul className="grid gap-3 md:grid-cols-2">
              {domains.map((d) => (
                <li key={d.id} className="card p-4">
                  <div className="mb-1 flex items-center gap-2">
                    <h2 className="font-semibold">{d.name}</h2>
                    <span className="font-mono text-xs text-muted">{d.code}</span>
                    {d.is_system && <Badge tone="neutral">Système</Badge>}
                    {d.types_count === 0 && <span className="ms-auto">{domainForm(d)}</span>}
                  </div>
                  {d.description && <p className="text-sm text-muted">{d.description}</p>}
                  {d.types_count > 0 && (
                    <p className="text-xs text-muted">Alimenté par les types : modifiez les types pour le changer.</p>
                  )}
                  <ul className="mt-2 flex flex-wrap gap-1.5">
                    {d.values
                      .filter((v) => v.is_active)
                      .map((v) => (
                        <li
                          key={v.id}
                          title={v.description || v.code}
                          className="rounded-full bg-gray-100 px-2 py-0.5 text-xs dark:bg-gray-800"
                        >
                          {v.label}
                        </li>
                      ))}
                  </ul>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </>
  );
}
