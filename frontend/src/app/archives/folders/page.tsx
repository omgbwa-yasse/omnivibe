import type { Metadata } from "next";
import Link from "next/link";
import { FolderClosed, FolderOpen, Plus, Search } from "lucide-react";

import { MobileFold } from "@/components/mobile-fold";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

import { DisplaySwitch, asDisplay } from "../documents-view";
import type { FolderRow, TypeRow } from "./types";

export const metadata: Metadata = { title: "Dossiers — Archivage" };

type Search = { q?: string; type?: string; display?: string };

/** Module 14 — folders (typed, with their structural metadata) holding digital documents. */
export default async function FoldersPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const display = asDisplay(sp.display) === "grid" ? "grid" : "list";
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <ApiErrorState error={new Error("Aucune entité")} />;
  let rows: FolderRow[], types: TypeRow[];
  try {
    const p = new URLSearchParams({ entity: String(entity.id) });
    if (sp.q) p.set("q", sp.q);
    if (sp.type) p.set("type_id", sp.type);
    [rows, types] = await Promise.all([
      request<{ data: FolderRow[] }>("GET", `/archives/folders?${p}`).then((r) => r.data),
      request<{ data: TypeRow[] }>("GET", `/archives/metadata/types?entity=${entity.id}&kind=folder`).then(
        (r) => r.data,
      ),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/archives/folders?${p}`;
  };
  return (
    <>
      <ControlPanel
        crumbs={[{ label: "Archivage", href: "/archives" }, { label: "Dossiers" }]}
        actions={
          <Link href="/archives/folders/new" className="btn-primary">
            <Plus className="size-4" aria-hidden /> Nouveau dossier
          </Link>
        }
      >
        <form role="search" className="relative w-60">
          {sp.type && <input type="hidden" name="type" value={sp.type} />}
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder="Rechercher un dossier…"
            aria-label="Rechercher un dossier"
            className="input ps-8"
          />
        </form>
      </ControlPanel>
      <div className="grid gap-4 p-4 lg:grid-cols-[220px_1fr]">
        <MobileFold below="lg" label="Types de dossiers">
          <nav aria-label="Types de dossiers" className="card h-fit p-3 text-sm">
            <h2 className="mb-2 font-medium">Types de dossiers</h2>
            <ul className="space-y-0.5">
              {[{ id: 0, name: "Tous" }, ...types.filter((t) => t.is_active)].map((t) => {
                const active = (sp.type ?? "") === (t.id ? String(t.id) : "");
                return (
                  <li key={t.id}>
                    <Link
                      href={href({ type: t.id ? String(t.id) : undefined })}
                      aria-current={active ? "page" : undefined}
                      className={`block rounded px-2 py-1 ${active ? "bg-brand-subtle text-brand" : "hover:bg-gray-100 dark:hover:bg-gray-800"}`}
                    >
                      {t.name}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
        </MobileFold>
        <div className="space-y-3">
          <div className="flex">
            <span className="ms-auto">
              <DisplaySwitch current={display} href={(d) => href({ display: d === "list" ? undefined : d })} />
            </span>
          </div>
          {rows.length === 0 ? (
            <div className="card">
              <EmptyState title="Aucun dossier. Créez-en un, puis joignez-y vos documents numériques." />
            </div>
          ) : display === "grid" ? (
            <ul className="grid grid-cols-[repeat(auto-fill,minmax(200px,1fr))] gap-3">
              {rows.map((f) => (
                <li key={f.id}>
                  <Link
                    href={`/archives/folders/${f.id}`}
                    className="card flex h-full flex-col gap-2 p-4 hover:border-brand"
                  >
                    <FolderClosed className="size-10 text-amber-500" aria-hidden />
                    <span className="line-clamp-2 font-medium">{f.title}</span>
                    <span className="font-mono text-xs text-muted">{f.reference}</span>
                    <span className="mt-auto flex items-center justify-between text-xs text-muted">
                      <span>{f.type_name ?? "Dossier"}</span>
                      <span className="tabular-nums">{f.documents_count ?? 0} doc.</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <ul className="card divide-y divide-line">
              {rows.map((f) => (
                <li key={f.id} className="flex items-center gap-3 px-4 py-3 hover:bg-gray-100 dark:hover:bg-gray-800">
                  {f.status === "open" ? (
                    <FolderOpen className="size-5 shrink-0 text-amber-500" aria-hidden />
                  ) : (
                    <FolderClosed className="size-5 shrink-0 text-muted" aria-hidden />
                  )}
                  <div className="min-w-0 flex-1">
                    <Link href={`/archives/folders/${f.id}`} className="font-medium text-brand hover:underline">
                      {f.title}
                    </Link>
                    <p className="flex flex-wrap gap-x-3 text-sm text-muted">
                      <span className="font-mono">{f.reference}</span>
                      <span>{f.type_name ?? "Dossier"}</span>
                      <span>{f.node_label}</span>
                    </p>
                  </div>
                  <span className="text-sm text-muted tabular-nums">{f.documents_count ?? 0} document(s)</span>
                  {f.status === "closed" && <Badge tone="neutral">Clos</Badge>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </>
  );
}
