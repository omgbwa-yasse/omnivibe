import type { Metadata } from "next";
import Link from "next/link";
import { Search } from "lucide-react";

import { ModuleIcon } from "@/components/module-icon";
import { MobileFold } from "@/components/mobile-fold";
import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { listModules, request } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ValueButtons, ValueDialog, type ValueRow } from "./forms";

export const metadata: Metadata = { title: "Domaines de valeur" };

type ListInfo = { key: string; label: string; group: string; count: number };
type ModuleLists = { module: string; lists: ListInfo[] };

const PAGE = "/settings/domaines-valeur";

/** Every reference list of every application, in one place: modules on the left, values of the chosen list. */
export default async function ValueDomainsPage({
  searchParams,
}: {
  searchParams: Promise<{ list?: string; q?: string }>;
}) {
  const { t } = await getT();
  const sp = await searchParams;
  const q = (sp.q ?? "").trim().toLowerCase();
  let entityId = 0;
  let groups: ModuleLists[];
  let canEdit = false;
  let labels: Record<string, string> = {};
  let values: ValueRow[] = [];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    const [index, modules] = await Promise.all([
      request<{ can_edit: boolean; data: ModuleLists[] }>("GET", `/value-domains?entity=${entity.id}`),
      listModules(),
    ]);
    canEdit = index.can_edit;
    labels = Object.fromEntries(modules.map((m) => [m.name, t(`apps.${m.name}`, { defaultValue: m.label })]));
    groups = index.data;
    if (sp.list) {
      values = (
        await request<{ data: ValueRow[] }>(
          "GET",
          `/value-domains/${encodeURIComponent(sp.list)}/values?entity=${entity.id}`,
        )
      ).data;
    }
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const moduleLabel = (m: string) => labels[m] ?? m;
  const shown = groups
    .map((g) => ({
      ...g,
      lists:
        !q || moduleLabel(g.module).toLowerCase().includes(q)
          ? g.lists
          : g.lists.filter((l) => l.label.toLowerCase().includes(q)),
    }))
    .filter((g) => g.lists.length)
    .sort((a, b) => moduleLabel(a.module).localeCompare(moduleLabel(b.module)));
  const current = groups
    .flatMap((g) => g.lists.map((l) => ({ ...l, module: g.module })))
    .find((l) => l.key === sp.list);
  const total = groups.reduce((n, g) => n + g.lists.length, 0);
  const href = (key: string) => `${PAGE}?list=${encodeURIComponent(key)}${q ? `&q=${encodeURIComponent(q)}` : ""}`;

  return (
    <>
      <ControlPanel crumbs={[{ label: t("config.title"), href: "/settings" }, { label: "Domaines de valeur" }]} />
      <div className="grid gap-4 p-4 lg:grid-cols-[22rem_1fr]">
        <MobileFold below="lg" label="Listes par application" summary={current?.label}>
          <nav aria-label="Listes par application" className="card flex max-h-[calc(100vh-9rem)] flex-col">
            <form className="border-b p-3" action={PAGE}>
              {sp.list && <input type="hidden" name="list" value={sp.list} />}
              <label className="relative block">
                <span className="sr-only">Rechercher une liste ou une application</span>
                <Search className="absolute left-2 top-2.5 size-4 text-muted" aria-hidden />
                <input
                  name="q"
                  defaultValue={sp.q}
                  placeholder={`Rechercher parmi ${total} listes…`}
                  className="input w-full pl-8"
                />
              </label>
            </form>
            <div className="overflow-y-auto p-2">
              {shown.length === 0 && <p className="p-2 text-sm text-muted">Aucune liste ne correspond.</p>}
              {shown.map((g) => (
                <details key={g.module} open={!!q || g.lists.some((l) => l.key === sp.list)} className="mb-1">
                  <summary className="flex cursor-pointer items-center gap-2 rounded px-2 py-1.5 hover:bg-gray-50 dark:hover:bg-gray-900">
                    <ModuleIcon name={g.module} />
                    <span className="flex-1 text-sm font-medium">{moduleLabel(g.module)}</span>
                    <span className="text-xs text-muted">{g.lists.length}</span>
                  </summary>
                  <ul className="ml-9 border-l pl-2">
                    {g.lists.map((l) => (
                      <li key={l.key}>
                        <Link
                          href={href(l.key)}
                          aria-current={l.key === sp.list ? "page" : undefined}
                          className={`flex items-center justify-between rounded px-2 py-1 text-sm hover:bg-gray-50 dark:hover:bg-gray-900 ${
                            l.key === sp.list ? "bg-brand/10 font-medium text-brand" : ""
                          }`}
                        >
                          <span>
                            {l.label}
                            {l.group && <span className="block text-xs text-muted">{l.group}</span>}
                          </span>
                          <span className="text-xs text-muted">{l.count}</span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                </details>
              ))}
            </div>
          </nav>
        </MobileFold>

        <section className="card" aria-labelledby="values-title">
          {!current ? (
            <div className="p-6">
              <h1 id="values-title" className="mb-1 text-xl font-medium">
                Domaines de valeur
              </h1>
              <p className="text-sm text-muted">
                Toutes les listes de valeurs des applications (types, catégories, natures…) réunies au même endroit.
                Choisissez une liste à gauche pour en gérer les valeurs. Une valeur déjà utilisée ne peut pas être
                supprimée : désactivez-la, elle reste sur les fiches existantes mais n&apos;est plus proposée.
              </p>
              <p className="mt-3 text-sm">
                {total} listes dans {groups.length} applications.
              </p>
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-3 border-b p-4">
                <ModuleIcon name={current.module} />
                <div className="flex-1">
                  <p className="text-xs text-muted">{moduleLabel(current.module)}</p>
                  <h1 id="values-title" className="text-xl font-medium">
                    {current.label}
                  </h1>
                </div>
                {canEdit && <ValueDialog listKey={current.key} entityId={entityId} />}
              </div>
              {values.length === 0 ? (
                <p className="p-4 text-sm text-muted">Cette liste est vide.</p>
              ) : (
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
                    <tr>
                      {["Ordre", "Code", "Libellé", "État", ""].map((h, i) => (
                        <th key={i} scope="col" className="px-4 py-2 text-left font-medium">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {values.map((v) => (
                      <tr key={v.id} className={`border-t ${v.is_active ? "" : "text-muted"}`}>
                        <td className="px-4 py-2 tabular-nums">{v.order}</td>
                        <td className="px-4 py-2 font-mono text-xs">{v.code}</td>
                        <td className="px-4 py-2">
                          {v.label}
                          {v.is_system && <span className="ml-2 text-xs text-muted">(livrée)</span>}
                        </td>
                        <td className="px-4 py-2">{v.is_active ? "Active" : "Désactivée"}</td>
                        <td className="px-4 py-2">
                          {canEdit && (
                            <div className="flex items-center justify-end gap-1">
                              <ValueDialog listKey={current.key} entityId={entityId} value={v} />
                              <ValueButtons listKey={current.key} entityId={entityId} value={v} />
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
