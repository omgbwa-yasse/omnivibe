import type { Metadata } from "next";
import Link from "next/link";

import { AddonButton } from "@/components/addon-button";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

export const metadata: Metadata = { title: "Recherche dans les documents" };

type Item = { id: string; title: string; node: string; version: number; snippet: string };
type Stats = {
  documents: number;
  indexed: number;
  missing: number;
  by_state: Record<string, number>;
  can_reindex?: boolean;
};

/** Add-on archives_fulltext: search inside the content of the archived files, with the archives rights. */
export default async function FulltextPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const q = ((await searchParams).q ?? "").trim();
  let items: Item[] = [];
  let stats: Stats;
  let eid: number;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    eid = entity.id;
    stats = await request<Stats>("GET", `/archives_fulltext/stats?entity=${eid}`);
    if (q.length >= 2) {
      items = (
        await request<{ items: Item[] }>("GET", `/archives_fulltext/search?entity=${eid}&q=${encodeURIComponent(q)}`)
      ).items;
    }
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: "Archivage", href: "/archives" }, { label: "Recherche dans les documents" }]} />
      <div className="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
        <h1 className="text-xl font-semibold">Recherche dans les documents</h1>
        <form role="search" className="flex gap-2">
          <label htmlFor="q" className="sr-only">
            Mots à chercher
          </label>
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={q}
            placeholder="Mots contenus dans les fichiers"
            className="input flex-1"
          />
          <button className="btn-primary">Chercher</button>
        </form>
        <p className="text-xs text-muted">
          {stats.by_state.ok ?? 0} documents lus sur {stats.documents}
          {stats.by_state.unsupported ? ` · ${stats.by_state.unsupported} formats non lus (images, scans)` : ""}
          {stats.missing ? ` · ${stats.missing} pas encore indexés` : ""}
        </p>
        {stats.can_reindex && stats.missing > 0 && (
          <AddonButton
            path="/archives_fulltext/reindex"
            page="/archives/search"
            label="Indexer les documents restants"
            fields={{ entity: eid }}
            ok="Indexation terminée."
          />
        )}
        {q.length >= 2 && items.length === 0 && <p className="text-muted">Aucun document ne contient « {q} ».</p>}
        <ul className="flex flex-col gap-2">
          {items.map((r) => (
            <li key={r.id} className="card p-3">
              <Link href={`/archives/${r.id}`} className="font-medium text-brand underline">
                {r.title}
              </Link>
              <span className="ml-2 text-xs text-muted">
                {r.node} · v{r.version}
              </span>
              <p className="mt-1 text-sm text-muted">{r.snippet}</p>
            </li>
          ))}
        </ul>
      </div>
    </>
  );
}
