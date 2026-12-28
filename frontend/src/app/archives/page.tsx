import type { Metadata } from "next";
import Link from "next/link";
import {
  ChevronRight,
  FileDown,
  FolderClosed,
  FolderTree,
  SlidersHorizontal,
  Home,
  Plus,
  Search,
  Settings2,
  Tags,
  TriangleAlert,
} from "lucide-react";

import { MobileFold } from "@/components/mobile-fold";
import { AddonLink } from "@/components/addon-link";
import { ApiErrorState, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import {
  Document,
  archivesChecklist,
  archivesPermissions,
  disposalListUrl,
  filingPlan,
  paginate,
  request,
  type Checklist,
  type DocumentRow,
  type FilingNodeRow,
  type Page,
} from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { DisplaySwitch, DocumentsView, asDisplay } from "./documents-view";
import { FILTER_KEYS, type FilterValues } from "./filter-keys";
import { ArchiveFilters } from "./filters";
import type { FolderDetail, FolderRow } from "./folders/types";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("archives.title") };
}

type Search = FilterValues & {
  q?: string;
  page?: string;
  node?: string;
  folder?: string;
  view?: "due";
  display?: string;
  sel?: string;
};

type Container = {
  key: string;
  kind: "node" | "folder";
  href: string;
  code: string;
  title: string;
  count: number | null;
  meta?: string;
};

/** A07 — Archives home: browse root › headings › folders › documents, or filter the whole plan (flat list);
 * A08 — documents whose final action is due. */
export default async function ArchivesPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);
  const due = sp.view === "due";
  const display = asDisplay(sp.display);
  const filtered = FILTER_KEYS.some((k) => sp[k]);
  const flat = due || filtered || !!sp.q;

  let result: Page<DocumentRow> | null = null;
  let plan: FilingNodeRow[] = [];
  let check: Checklist;
  let entityId = 0;
  let canDispose = false;
  let producers: { id: number; name: string; code: string }[] = [];
  let types: { id: number; name: string }[] = [];
  let folder: FolderDetail | null = null;
  const folderChain: { id: string; title: string }[] = [];
  let nodeFolders: FolderRow[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    let perms: { dispose: boolean };
    [plan, check, perms, producers, types] = await Promise.all([
      filingPlan(entity.id),
      archivesChecklist(entity.id),
      archivesPermissions(entity.id),
      request<{ data: { id: number; name: string; code: string }[] }>(
        "GET",
        `/archives/producers?entity=${entity.id}`,
      ).then((r) => r.data),
      request<{ data: { id: number; name: string }[] }>(
        "GET",
        `/archives/metadata/types?entity=${entity.id}&kind=document`,
      ).then((r) => r.data),
    ]);
    canDispose = perms.dispose;

    if (!flat && sp.folder) {
      folder = await request<FolderDetail>("GET", `/archives/folders/${encodeURIComponent(sp.folder)}`);
      folderChain.unshift({ id: folder.id, title: folder.title });
      let parent = folder.parent_id;
      for (let i = 0; parent && i < 12; i++) {
        const p = await request<FolderDetail>("GET", `/archives/folders/${encodeURIComponent(parent)}`);
        folderChain.unshift({ id: p.id, title: p.title });
        parent = p.parent_id;
      }
    }
    const nodeId = folder ? String(folder.node_id) : sp.node;

    let query = Document.where("entity", "=", entity.id);
    if (flat) {
      if (sp.q) query = query.where("q", "=", sp.q);
      if (sp.plan) query = query.where("node_id", "=", sp.plan);
      if (sp.producer) query = query.where("producer_id", "=", sp.producer);
      if (sp.recent) query = query.where("recent", "=", sp.recent);
      if (sp.type) query = query.where("type_id", "=", sp.type);
      if (sp.status) query = query.where("status", "=", sp.status);
      if (sp.confidential) query = query.where("confidential", "=", sp.confidential);
      if (due) query = query.where("due", "=", "true");
      const order = due ? "disposal_due_on" : sp.recent ? "updated_at" : "created_at";
      result = await paginate<DocumentRow>(query.orderBy(order, due ? "asc" : "desc"), page);
    } else if (folder) {
      result = await paginate<DocumentRow>(query.where("folder_id", "=", folder.id).orderBy("title", "asc"), page);
    } else if (nodeId) {
      const [docs, f] = await Promise.all([
        paginate<DocumentRow>(query.where("in_node", "=", nodeId).orderBy("title", "asc"), page),
        request<{ data: FolderRow[] }>("GET", `/archives/folders?entity=${entity.id}&in_node=${nodeId}`).then(
          (r) => r.data,
        ),
      ]);
      result = docs;
      nodeFolders = f;
    }
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }

  const active = plan.filter((n) => n.is_active);
  const byId = new Map(active.map((n) => [n.id, n]));
  const activeFilters = FILTER_KEYS.filter((k) => sp[k]).length;
  const currentNodeId = folder ? folder.node_id : sp.node ? Number(sp.node) : null;
  const nodeChain: FilingNodeRow[] = [];
  for (
    let n = currentNodeId ? byId.get(currentNodeId) : undefined;
    n;
    n = n.parent_id ? byId.get(n.parent_id) : undefined
  )
    nodeChain.unshift(n);
  const depth = (n: FilingNodeRow) => {
    let d = 0;
    for (
      let p = n.parent_id ? byId.get(n.parent_id) : undefined;
      p && d < 10;
      p = p.parent_id ? byId.get(p.parent_id) : undefined
    )
      d++;
    return d;
  };
  const ordered: FilingNodeRow[] = [];
  const walk = (parent: number | null) =>
    active
      .filter((n) => (n.parent_id ?? null) === parent || (parent === null && n.parent_id && !byId.has(n.parent_id)))
      .sort((a, b) => a.code.localeCompare(b.code, undefined, { numeric: true }))
      .forEach((n) => {
        ordered.push(n);
        walk(n.id);
      });
  walk(null);

  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/archives${p.size ? `?${p}` : ""}`;
  };
  const go = (over: Partial<Search>) =>
    href({ node: undefined, folder: undefined, page: undefined, sel: undefined, ...over });
  const clearFilters = href(
    Object.fromEntries([...FILTER_KEYS, "q", "view", "page", "sel"].map((k) => [k, undefined])) as Partial<Search>,
  );

  const containers: Container[] = flat
    ? []
    : folder
      ? folder.children.map((c) => ({
          key: `f${c.id}`,
          kind: "folder",
          href: go({ folder: c.id }),
          code: c.reference,
          title: c.title,
          count: c.documents_count,
          meta: c.type_name ?? undefined,
        }))
      : [
          ...active
            .filter((n) => (currentNodeId ? n.parent_id === currentNodeId : !n.parent_id || !byId.has(n.parent_id)))
            .sort((a, b) => a.code.localeCompare(b.code, undefined, { numeric: true }))
            .map<Container>((n) => ({
              key: `n${n.id}`,
              kind: "node",
              href: go({ node: String(n.id) }),
              code: n.code,
              title: n.title,
              count: n.documents_count,
            })),
          ...nodeFolders.map<Container>((f) => ({
            key: `f${f.id}`,
            kind: "folder",
            href: go({ folder: f.id }),
            code: f.reference,
            title: f.title,
            count: f.documents_count,
            meta: [f.type_name, f.producer_name].filter(Boolean).join(" · ") || undefined,
          })),
        ];
  const rows = result?.rows ?? [];
  const selected = display === "split" ? (rows.find((d) => d.id === sp.sel) ?? rows[0] ?? null) : null;
  const tab = (on: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${on ? "bg-brand text-white dark:text-gray-950" : "text-muted hover:text-fg"}`;
  const crumbLink = "rounded px-1 hover:bg-gray-100 hover:text-fg dark:hover:bg-gray-800";

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("archives.title") }]}
        actions={
          check.complete && (
            <Link
              href={
                folder
                  ? `/archives/new?folder=${folder.id}`
                  : currentNodeId
                    ? `/archives/new?node=${currentNodeId}`
                    : "/archives/new"
              }
              className="btn-primary"
            >
              <Plus className="size-4" aria-hidden /> {t("archives.new")}
            </Link>
          )
        }
      >
        <form role="search" className="relative w-60">
          {sp.view && <input type="hidden" name="view" value={sp.view} />}
          {FILTER_KEYS.map((k) => sp[k] && <input key={k} type="hidden" name={k} value={sp[k]} />)}
          <label htmlFor="q" className="sr-only">
            {t("archives.searchPlaceholder")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder={t("archives.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        {result && <Pager {...result} href={(p) => href({ page: String(p) })} />}
        <AddonLink addon="bulk_scanning" href="/archives/scanning" label="Numérisation par lots" />
        <AddonLink addon="evidential_archiving" href="/archives/integrity" label="Intégrité" />
      </ControlPanel>

      <div className="flex flex-wrap items-center gap-2 px-4 pt-4">
        <nav
          aria-label={t("archives.tabs.label")}
          className="flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          <Link
            href={href({ view: undefined, page: undefined })}
            aria-current={!due ? "page" : undefined}
            className={tab(!due)}
          >
            {t("archives.tabs.all")}
          </Link>
          <Link href={go({ view: "due" })} aria-current={due ? "page" : undefined} className={tab(due)}>
            {t("archives.tabs.due")}
          </Link>
        </nav>
        {due && canDispose && (
          <a href={disposalListUrl(entityId)} className="btn-secondary">
            <FileDown className="size-4" aria-hidden /> {t("archives.due.disposalList")}
          </a>
        )}
        <span className="ms-auto flex flex-wrap items-center gap-2">
          <DisplaySwitch
            current={display}
            href={(d) => href({ display: d === "list" ? undefined : d, sel: undefined })}
          />
          <Link href="/archives/folders" className="btn-secondary">
            <FolderClosed className="size-4" aria-hidden /> Dossiers
          </Link>
          <Link href="/archives/metadata" className="btn-secondary">
            <Tags className="size-4" aria-hidden /> Métadonnées
          </Link>
          <Link href="/archives/plan" className="btn-secondary">
            <Settings2 className="size-4" aria-hidden /> {t("archives.tabs.plan")}
          </Link>
        </span>
      </div>

      {!check.complete && (
        <p
          role="status"
          className="mx-4 mt-4 flex flex-wrap items-center gap-2 rounded-md bg-warning-subtle p-3 text-sm text-warning-text dark:bg-warning/15 dark:text-amber-300"
        >
          <TriangleAlert className="size-4" aria-hidden /> {t("archives.notConfigured")}
          <Link href="/archives/plan" className="font-medium underline">
            {t("archives.configure")}
          </Link>
        </p>
      )}

      <div className="px-4 pt-4">
        <MobileFold
          label="Filtres"
          summary={activeFilters ? `${activeFilters} actif${activeFilters > 1 ? "s" : ""}` : "aucun"}
          icon={<SlidersHorizontal className="size-4 text-muted" aria-hidden />}
        >
          <ArchiveFilters
            values={sp}
            keep={{ q: sp.q, view: sp.view, display: sp.display }}
            plan={ordered.map((n) => ({
              value: String(n.id),
              label: `${"\u00a0\u00a0".repeat(depth(n))}${n.code} ${n.title}`,
            }))}
            producers={producers.map((u) => ({
              value: String(u.id),
              label: u.code ? `${u.code} · ${u.name}` : u.name,
            }))}
            types={types.map((x) => ({ value: String(x.id), label: x.name }))}
            clearHref={clearFilters}
          />
        </MobileFold>
      </div>

      <div className="grid gap-4 p-4 lg:grid-cols-[260px_1fr]">
        <MobileFold
          below="lg"
          label={t("archives.plan.title")}
          summary={flat ? undefined : (nodeChain.at(-1)?.title ?? "Racine")}
          icon={<FolderTree className="size-4 text-muted" aria-hidden />}
        >
          <nav aria-label={t("archives.plan.title")} className="card h-fit p-3 text-sm">
            <h2 className="mb-2 flex items-center gap-2 font-medium">
              <FolderTree className="size-4 text-muted" aria-hidden /> {t("archives.plan.title")}
            </h2>
            <ul className="space-y-0.5">
              <li>
                <Link
                  href={go({})}
                  aria-current={!flat && !currentNodeId ? "page" : undefined}
                  className={`flex items-center gap-2 rounded px-2 py-1 ${!flat && !currentNodeId ? "bg-brand-subtle text-brand" : "hover:bg-gray-100 dark:hover:bg-gray-800"}`}
                >
                  <Home className="size-3.5" aria-hidden /> Racine
                </Link>
              </li>
              {ordered.map((n) => {
                const on = !flat && currentNodeId === n.id;
                const inPath = !flat && nodeChain.some((c) => c.id === n.id);
                return (
                  <li key={n.id} style={{ paddingInlineStart: `${depth(n) * 0.75}rem` }}>
                    <Link
                      href={go({ node: String(n.id) })}
                      aria-current={on ? "page" : undefined}
                      className={`flex gap-2 rounded px-2 py-1 ${on ? "bg-brand-subtle text-brand" : inPath ? "font-medium" : "hover:bg-gray-100 dark:hover:bg-gray-800"}`}
                    >
                      <span className="font-mono text-xs text-muted">{n.code}</span>
                      <span className="min-w-0 flex-1 truncate">{n.title}</span>
                      <span className="text-xs text-muted tabular-nums">{n.documents_count}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
        </MobileFold>

        <div className="flex min-w-0 flex-col gap-3">
          {flat ? (
            <p className="text-sm text-muted" role="status">
              {result?.total ?? 0} document(s) sur tout le plan de classement
              {(filtered || sp.q) && (
                <>
                  {" · "}
                  <Link href={clearFilters} className="text-brand underline">
                    revenir à l&apos;arborescence
                  </Link>
                </>
              )}
            </p>
          ) : (
            <nav aria-label="Emplacement" className="flex flex-wrap items-center gap-1 text-sm text-muted">
              <Link href={go({})} className={crumbLink}>
                Racine
              </Link>
              {nodeChain.map((n) => (
                <span key={n.id} className="flex items-center gap-1">
                  <ChevronRight className="size-3.5" aria-hidden />
                  <Link href={go({ node: String(n.id) })} className={crumbLink}>
                    <span className="font-mono text-xs">{n.code}</span> {n.title}
                  </Link>
                </span>
              ))}
              {folderChain.map((f, i) => (
                <span key={f.id} className="flex items-center gap-1">
                  <ChevronRight className="size-3.5" aria-hidden />
                  {i === folderChain.length - 1 ? (
                    <span className="flex items-center gap-1 font-medium text-fg" aria-current="page">
                      <FolderClosed className="size-3.5" aria-hidden /> {f.title}
                    </span>
                  ) : (
                    <Link href={go({ folder: f.id })} className={`flex items-center gap-1 ${crumbLink}`}>
                      <FolderClosed className="size-3.5" aria-hidden /> {f.title}
                    </Link>
                  )}
                </span>
              ))}
              {folder && (
                <Link href={`/archives/folders/${folder.id}`} className="ms-auto text-xs text-brand underline">
                  Fiche du dossier
                </Link>
              )}
            </nav>
          )}

          {containers.length > 0 && (
            <ul className="card divide-y divide-line" aria-label="Rubriques et dossiers">
              {containers.map((c) => (
                <li key={c.key}>
                  <Link
                    href={c.href}
                    className="flex items-center gap-3 px-3 py-2 hover:bg-gray-50 dark:hover:bg-gray-900"
                  >
                    {c.kind === "node" ? (
                      <FolderTree className="size-5 shrink-0 text-brand" aria-hidden />
                    ) : (
                      <FolderClosed className="size-5 shrink-0 text-amber-500" aria-hidden />
                    )}
                    {c.code && <span className="font-mono text-xs text-muted">{c.code}</span>}
                    <span className="min-w-0 flex-1 truncate font-medium">{c.title}</span>
                    {c.meta && <span className="hidden text-xs text-muted sm:inline">{c.meta}</span>}
                    {c.count !== null && <span className="text-xs text-muted tabular-nums">{c.count} doc.</span>}
                    <ChevronRight className="size-4 text-muted" aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          )}

          {rows.length > 0 ? (
            <DocumentsView
              rows={rows}
              display={display}
              selected={selected}
              selectHref={(id) => href({ sel: id })}
              intl={intl}
              statusLabel={(st) => t(`archives.status.${st}`)}
            />
          ) : (
            containers.length === 0 && (
              <div className="card">
                <EmptyState
                  title={
                    due
                      ? t("archives.empty.due")
                      : flat
                        ? "Aucun document ne correspond à ces filtres."
                        : currentNodeId
                          ? "Ce niveau est vide."
                          : t("archives.empty.all")
                  }
                />
              </div>
            )
          )}
        </div>
      </div>
    </>
  );
}
