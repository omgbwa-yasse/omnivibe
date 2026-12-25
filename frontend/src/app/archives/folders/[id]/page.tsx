import type { Metadata } from "next";
import Link from "next/link";
import { FileText, FolderClosed, FolderPlus } from "lucide-react";

import { Field, Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Document, paginate, request, type DocumentRow } from "@/lib/api";

import { DisplaySwitch, DocumentsView, asDisplay } from "../../documents-view";
import { fileInFolder, updateFolder } from "../../metadata-actions";
import { MetadataInputs, MetadataValues, type MetaField } from "../../metadata-inputs";
import type { FolderDetail, TypeRow } from "../types";

export const metadata: Metadata = { title: "Dossier — Archivage" };

type Search = { display?: string; sel?: string; type?: string };

/** A folder: its metadata (shown, changed through « Modifier »), its sub-folders and its documents. */
export default async function FolderPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Search>;
}) {
  const { id } = await params;
  const sp = await searchParams;
  const { t, intl } = await getT();
  const display = asDisplay(sp.display);
  let f: FolderDetail,
    docs: DocumentRow[],
    docTypes: TypeRow[],
    docFields: MetaField[] = [];
  try {
    f = await request<FolderDetail>("GET", `/archives/folders/${encodeURIComponent(id)}`);
    const [page, types] = await Promise.all([
      paginate<DocumentRow>(
        Document.where("entity", "=", f.entity_id).where("folder_id", "=", f.id).orderBy("created_at", "desc"),
        1,
      ),
      request<{ data: TypeRow[] }>("GET", `/archives/metadata/types?entity=${f.entity_id}&kind=document`),
    ]);
    docs = page.rows;
    docTypes = types.data.filter(
      (x) => x.is_active && (!f.accepted_type_ids.length || f.accepted_type_ids.includes(x.id)),
    );
    if (sp.type)
      docFields = (await request<{ data: MetaField[] }>("GET", `/archives/metadata/types/${sp.type}/form`)).data;
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/archives/folders/${f.id}?${p}`;
  };
  const selected = display === "split" ? (docs.find((d) => d.id === sp.sel) ?? docs[0] ?? null) : null;
  const open = f.status === "open";
  const chosenType = docTypes.find((x) => String(x.id) === sp.type);

  return (
    <>
      <ControlPanel
        crumbs={[
          { label: "Archivage", href: "/archives" },
          { label: "Dossiers", href: "/archives/folders" },
          { label: f.title },
        ]}
        actions={
          open && (
            <Link href={`/archives/folders/new?parent=${f.id}`} className="btn-secondary">
              <FolderPlus className="size-4" aria-hidden /> Sous-dossier
            </Link>
          )
        }
      />
      <div className="grid gap-4 p-4 xl:grid-cols-[1fr_360px]">
        <div className="min-w-0 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="flex items-center gap-2 text-xl font-semibold">
              <FolderClosed className="size-6 text-amber-500" aria-hidden /> {f.title}
            </h1>
            <span className="font-mono text-sm text-muted">{f.reference}</span>
            {!open && <Badge tone="neutral">Clos</Badge>}
            <span className="ms-auto">
              <DisplaySwitch
                current={display}
                href={(d) => href({ display: d === "list" ? undefined : d, sel: undefined })}
              />
            </span>
          </div>

          {f.children.length > 0 && (
            <ul className="flex flex-wrap gap-2">
              {f.children.map((c) => (
                <li key={c.id}>
                  <Link href={`/archives/folders/${c.id}`} className="btn-secondary">
                    <FolderClosed className="size-4 text-amber-500" aria-hidden /> {c.title}
                  </Link>
                </li>
              ))}
            </ul>
          )}

          {docs.length ? (
            <DocumentsView
              rows={docs}
              display={display}
              selected={selected}
              selectHref={(d) => href({ sel: d })}
              intl={intl}
              statusLabel={(s) => t(`archives.status.${s}`)}
            />
          ) : (
            <div className="card p-6 text-center text-sm text-muted">
              <FileText className="mx-auto mb-2 size-8" aria-hidden />
              Ce dossier est vide : joignez-y un document numérique.
            </div>
          )}
        </div>

        <aside className="space-y-4">
          <section className="card p-4">
            <div className="mb-3 flex items-center gap-2">
              <h2 className="font-semibold">{f.type_name ?? "Dossier"}</h2>
              <span className="ms-auto">
                <SubmitForm action={updateFolder} tone="secondary" label="Modifier">
                  <input type="hidden" name="id" value={f.id} />
                  <Field name="title" label="Intitulé" required defaultValue={f.title} />
                  <Select
                    name="status"
                    label="État"
                    defaultValue={f.status}
                    options={[
                      { value: "open", label: "Ouvert" },
                      { value: "closed", label: "Clos" },
                    ]}
                  />
                  <MetadataInputs fields={f.fields} />
                </SubmitForm>
              </span>
            </div>
            <p className="mb-3 text-sm text-muted">{f.node_label}</p>
            <MetadataValues fields={f.fields} />
          </section>

          {open && (
            <section className="card p-4">
              <h2 className="mb-2 font-semibold">Joindre un document</h2>
              <p className="mb-2 text-sm text-muted">Type de document :</p>
              <ul className="mb-3 flex flex-wrap gap-1.5">
                {docTypes.map((d) => (
                  <li key={d.id}>
                    <Link
                      href={href({ type: String(d.id) })}
                      scroll={false}
                      className={`rounded-full px-2.5 py-1 text-xs ${chosenType?.id === d.id ? "bg-brand text-white dark:text-gray-950" : "bg-gray-100 dark:bg-gray-800"}`}
                    >
                      {d.name}
                    </Link>
                  </li>
                ))}
              </ul>
              {chosenType && (
                <SubmitForm action={fileInFolder} label={`Joindre : ${chosenType.name}`}>
                  <input type="hidden" name="entity_id" value={f.entity_id} />
                  <input type="hidden" name="folder_id" value={f.id} />
                  <input type="hidden" name="type_id" value={chosenType.id} />
                  <Field name="title" label="Titre du document" required />
                  <Field name="file" label="Fichier" type="file" required />
                  <MetadataInputs fields={docFields} />
                </SubmitForm>
              )}
            </section>
          )}
        </aside>
      </div>
    </>
  );
}
