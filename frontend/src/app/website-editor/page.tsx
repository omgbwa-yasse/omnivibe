import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { previewToken, type BlockType, type PageRow } from "./actions";
import { Editor } from "./editor";

export const metadata: Metadata = { title: "Éditeur de site" };

type Site = { id: number; name: string; slug: string; status: string };
type List<T> = { data: T[] };

/** Module 130 — live editor: page outline, draft preview and the AI editor (module 8 with the website-editor skill). */
export default async function WebsiteEditorPage({
  searchParams,
}: {
  searchParams: Promise<{ site?: string; page?: string }>;
}) {
  const sp = await searchParams;
  let entityId: number;
  let sites: Site[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    sites = (await request<List<Site>>("GET", `/website/sites?entity=${entity.id}&limit=100`)).data;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? "Choisissez une entité." : error} />;
  }
  const site = sites.find((s) => String(s.id) === sp.site) ?? sites[0];
  if (!site) {
    return (
      <>
        <ControlPanel crumbs={[{ label: "Site web", href: "/apps/website" }, { label: "Éditeur" }]} />
        <EmptyState
          title="Aucun site"
          action={
            <Link className="underline" href="/apps/website/sites?new=1">
              Créer un site
            </Link>
          }
        />
      </>
    );
  }
  const pages = (await request<List<PageRow>>("GET", `/website/pages?site_id=${site.id}&limit=200`)).data;
  const page = pages.find((p) => String(p.id) === sp.page) ?? pages.find((p) => p.path === "") ?? pages[0];
  const catalog = (await request<{ blocks: BlockType[] }>("GET", `/website/blocks?site=${site.id}`)).blocks;
  const token = await previewToken(site.id);
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Site web", href: "/apps/website" }, { label: "Éditeur" }, { label: site.name }]}
        actions={
          <form className="flex items-center gap-2" action="/website-editor">
            <select name="site" defaultValue={site.id} className="rounded border border-line px-2 py-1 text-sm">
              {sites.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <button className="rounded border border-line px-2 py-1 text-sm">Ouvrir</button>
            <a
              className="rounded border border-line px-2 py-1 text-sm"
              href={`/s/${site.slug}/`}
              target="_blank"
              rel="noreferrer"
            >
              Voir le site public
            </a>
          </form>
        }
      />
      {page ? (
        <Editor
          key={page.id}
          entityId={entityId}
          site={site}
          pages={pages.map(({ id, title, path, status }) => ({ id, title, path, status }))}
          initial={page}
          catalog={catalog}
          token={token}
        />
      ) : (
        <EmptyState
          title="Ce site n'a pas encore de page"
          action={
            <Link className="underline" href={`/apps/website/sites/${site.id}`}>
              Créer les pages de départ (action « starter »)
            </Link>
          }
        />
      )}
    </>
  );
}
