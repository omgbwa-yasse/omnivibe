import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Base de connaissances" };

type Article = {
  id: number;
  slug: string;
  title: string;
  category: string | null;
  is_public: boolean;
  views: number;
  helpful: number;
  not_helpful: number;
  excerpt: string;
};

/** Add-on helpdesk_knowledge_base: help articles of the support team. */
export default async function KnowledgePage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q = "" } = await searchParams;
  let d: { data: Article[]; can_manage: boolean };
  let entityId = 0;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    d = await request("GET", `/helpdesk_kb/articles?entity=${entity.id}&q=${encodeURIComponent(q)}`);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const page = "/helpdesk/knowledge";
  return (
    <>
      <ControlPanel crumbs={[{ label: "Support", href: "/helpdesk" }, { label: "Base de connaissances" }]} />
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="flex-1 text-xl font-semibold">Base de connaissances</h1>
          <Link href={`/aide/${entityId}`} className="btn-secondary" target="_blank">
            Site d&apos;aide public
          </Link>
        </div>
        <form className="flex gap-2">
          <input name="q" defaultValue={q} className="input flex-1" placeholder="Rechercher un article…" />
          <button className="btn-secondary">Rechercher</button>
        </form>
        {d.can_manage && (
          <details className="card p-4">
            <summary className="cursor-pointer font-semibold">Nouvel article</summary>
            <div className="mt-3">
              <AddonButton
                path="/helpdesk_kb/articles"
                page={page}
                label="Enregistrer"
                ok="Article enregistré."
                primary
              >
                <div className="flex w-full flex-col gap-2">
                  <input
                    name="title"
                    required
                    className="input"
                    placeholder="Titre, par ex. « Mon imprimante n'imprime plus »"
                  />
                  <textarea name="body" required rows={6} className="input" placeholder="Solution, étape par étape" />
                  <label className="flex items-center gap-2 text-sm">
                    <input type="checkbox" name="is_public" value="true" /> Visible sur le site d&apos;aide public
                  </label>
                </div>
              </AddonButton>
            </div>
          </details>
        )}
        {d.data.length === 0 && <p className="text-muted">Aucun article.</p>}
        <ul className="flex flex-col gap-2">
          {d.data.map((a) => (
            <li key={a.id} className="card flex flex-col gap-1 p-3 text-sm">
              <div className="flex flex-wrap items-baseline gap-x-3">
                <span className="flex-1 font-medium">{a.title}</span>
                {a.category && <span className="text-muted">{a.category}</span>}
                <span className={a.is_public ? "text-success" : "text-muted"}>
                  {a.is_public ? "Public" : "Interne"}
                </span>
                <span className="text-muted">
                  {a.views} vue(s) · 👍 {a.helpful} · 👎 {a.not_helpful}
                </span>
              </div>
              <p className="text-muted">{a.excerpt}</p>
              {d.can_manage && (
                <div className="flex gap-2">
                  <AddonButton
                    path={`/helpdesk_kb/articles/${a.id}/public`}
                    page={page}
                    label={a.is_public ? "Rendre interne" : "Publier"}
                    ok="Fait."
                  />
                  <AddonButton
                    path={`/helpdesk_kb/articles/${a.id}/delete`}
                    page={page}
                    label="Supprimer"
                    ok="Supprimé."
                  />
                </div>
              )}
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
