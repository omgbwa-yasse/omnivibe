import type { Metadata } from "next";
import Link from "next/link";
import { Archive, BookOpen, FileDown, PenLine, Trash2, Users } from "lucide-react";

import { AiTabs, aiTitle } from "@/components/ai-tabs";
import { Select } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { deleteSkill } from "./actions";
import { setFolder } from "./folder-actions";
import { EditorsDialog, ImportDialog, SkillDialog, type SkillRow } from "./forms";

export const metadata: Metadata = { title: "Skills" };

type Lists = { system: SkillRow[]; personal: SkillRow[]; shared: SkillRow[]; sharing: boolean; enabled: boolean };
type LibrarySkill = { code: string; label: string; description: string; files: string[] };
type Folder = { node_id: number | null; headings: { id: number; label: string }[] };
type GenFile = { id: number; name: string; link: string; archived: string | null; created_at: string };

/** Skills of the assistant: my own and the shared ones (module 140), Omni's and the writing library (add-on
 * ai_skills), the archive heading where generated files are filed, and the files already generated. */
export default async function SkillsPage() {
  const { locale } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new Error("Aucune entité")} />;
  let lists: Lists;
  try {
    lists = await request<Lists>("GET", `/ai/skills?entity=${entity.id}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const [library, folder, files] = await Promise.all([
    request<{ data: LibrarySkill[] }>("GET", "/ai_skills/skills")
      .then((r) => r.data)
      .catch(() => null),
    request<Folder>("GET", `/ai_skills/folder?entity=${entity.id}`).catch(() => null),
    request<{ data: GenFile[] }>("GET", "/ai_skills/files")
      .then((r) => r.data)
      .catch(() => []),
  ]);
  const own = (s: SkillRow) => (
    <li key={`${s.kind}-${s.id ?? s.name}`} className="card p-4">
      <div className="mb-1 flex items-center gap-2">
        <h3 className="font-semibold">{s.name}</h3>
        {!s.is_active && <span className="text-xs text-muted">(désactivé)</span>}
        <span className="ms-auto flex items-center gap-1">
          {s.can_edit && <SkillDialog entityId={entity.id} skill={s} sharing={lists.sharing} />}
          {s.is_owner && s.kind === "shared" && <EditorsDialog entityId={entity.id} skill={s} />}
          {s.is_owner && (
            <form action={deleteSkill}>
              <input type="hidden" name="id" value={s.id ?? ""} />
              <button className="btn-ghost p-1" aria-label={`Supprimer ${s.name}`} title="Supprimer">
                <Trash2 className="size-4" aria-hidden />
              </button>
            </form>
          )}
        </span>
      </div>
      <p className="line-clamp-3 text-sm text-muted">{s.description}</p>
      {s.kind === "shared" && s.owner && <p className="mt-1 text-xs text-muted">Par {s.owner.name}</p>}
    </li>
  );
  return (
    <>
      <ControlPanel crumbs={[{ label: aiTitle(locale), href: "/assistant" }, { label: "Skills" }]} />
      <AiTabs current="skills" lang={locale} />
      <div className="mx-auto max-w-[1100px] space-y-8 p-4">
        <p className="text-sm text-muted">
          L&apos;assistant choisit seul le skill qui convient à votre demande ; vous pouvez aussi le nommer. Les
          fichiers qu&apos;il produit (Word, Excel, PDF, PowerPoint) s&apos;ouvrent depuis la conversation et sont
          classés dans votre dossier d&apos;archivage.
        </p>

        <section>
          <div className="mb-3 flex items-center gap-2">
            <h2 className="text-lg font-semibold">Mes skills</h2>
            <span className="ms-auto flex gap-2">
              <ImportDialog entityId={entity.id} sharing={lists.sharing} />
              <SkillDialog entityId={entity.id} sharing={lists.sharing} />
            </span>
          </div>
          {lists.personal.length ? (
            <ul className="grid gap-3 md:grid-cols-2">{lists.personal.map(own)}</ul>
          ) : (
            <p className="text-sm text-muted">Aucun skill personnel : écrivez-en un ou importez un fichier SKILL.md.</p>
          )}
        </section>

        {lists.shared.length > 0 && (
          <section>
            <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold">
              <Users className="size-4 text-brand" aria-hidden /> Partagés avec l&apos;organisation
            </h2>
            <ul className="grid gap-3 md:grid-cols-2">{lists.shared.map(own)}</ul>
          </section>
        )}

        <section>
          <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold">
            <Archive className="size-4 text-brand" aria-hidden /> Mes documents générés
          </h2>
          {folder ? (
            folder.headings.length ? (
              <div className="card mb-3 flex flex-wrap items-center gap-3 p-4 text-sm">
                <span>
                  Classés dans :{" "}
                  <strong>
                    {folder.headings.find((h) => h.id === folder.node_id)?.label ?? "aucun dossier (non archivés)"}
                  </strong>
                </span>
                <span className="ms-auto">
                  <SubmitForm action={setFolder} tone="secondary" label="Modifier le dossier">
                    <input type="hidden" name="entity_id" value={entity.id} />
                    <Select
                      label="Rubrique du plan de classement"
                      name="node_id"
                      defaultValue={folder.node_id ? String(folder.node_id) : ""}
                      options={[
                        { value: "", label: "Ne pas archiver" },
                        ...folder.headings.map((h) => ({ value: String(h.id), label: h.label })),
                      ]}
                    />
                  </SubmitForm>
                </span>
              </div>
            ) : (
              <p className="mb-3 text-sm text-muted">
                Pour archiver vos documents, activez l&apos;Archivage et créez le plan de classement.
              </p>
            )
          ) : null}
          {files.length ? (
            <ul className="card divide-y divide-line">
              {files.slice(0, 20).map((f) => (
                <li key={f.id} className="flex items-center gap-3 px-4 py-2 text-sm">
                  <FileDown className="size-4 text-muted" aria-hidden />
                  <a href={f.link} className="font-medium hover:underline">
                    {f.name}
                  </a>
                  <span className="text-muted">{new Date(f.created_at).toLocaleDateString(locale)}</span>
                  {f.archived && (
                    <Link href={f.archived} className="ms-auto text-brand hover:underline">
                      Voir dans l&apos;archivage
                    </Link>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted">Demandez par exemple : « Fais-en un document Word. »</p>
          )}
        </section>

        <section>
          <h2 className="mb-3 flex items-center gap-2 text-lg font-semibold">
            <BookOpen className="size-4 text-brand" aria-hidden /> Skills d&apos;Omni
          </h2>
          <ul className="grid gap-3 md:grid-cols-2">
            {lists.system.map(own)}
            {(library ?? []).map((s) => (
              <li key={`lib-${s.code}`} className="card p-4">
                <h3 className="mb-1 flex items-center gap-2 font-semibold">
                  <PenLine className="size-4 text-brand" aria-hidden /> {s.label}
                </h3>
                <p className="line-clamp-3 text-sm text-muted">{s.description}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
