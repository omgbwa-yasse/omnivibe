import type { Metadata } from "next";
import Link from "next/link";
import { Plus, Search } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { Entity, paginate, type EntityRow, type Page } from "@/lib/api";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("entities.title") };
}

/** List page template (design.md §7), backed by outlet-orm's query builder. */
export default async function EntitiesPage({ searchParams }: { searchParams: Promise<{ q?: string; page?: string }> }) {
  const { q = "", page: pageParam = "1" } = await searchParams;
  const { t } = await getT();
  const page = Math.max(1, Number.parseInt(pageParam, 10) || 1);
  const query = (q ? Entity.where("name", "like", q) : Entity.query()).orderBy("name", "asc");

  let result: Page<EntityRow>;
  try {
    result = await paginate<EntityRow>(query, page);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const href = (p: number) => `/entities?${new URLSearchParams({ ...(q && { q }), page: String(p) })}`;
  const cols = ["name", "organization", "country", "currency", "pack"] as const;

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("entities.title") }]}
        actions={
          <Link href="/entities/new" className="btn-primary">
            <Plus className="size-4" aria-hidden /> {t("common.new")}
          </Link>
        }
      >
        <form role="search" className="relative w-64">
          <label htmlFor="q" className="sr-only">
            {t("entities.searchLabel")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={q}
            type="search"
            placeholder={t("entities.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        <Pager {...result} href={href} />
      </ControlPanel>

      <div className="p-4">
        {result.rows.length === 0 ? (
          <div className="card">
            <EmptyState
              title={q ? t("entities.emptySearch", { q }) : t("entities.empty")}
              action={
                <Link href="/entities/new" className="btn-primary">
                  <Plus className="size-4" aria-hidden /> {t("entities.new")}
                </Link>
              }
            />
          </div>
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 text-xs text-muted dark:bg-gray-900">
                <tr>
                  {cols.map((c) => (
                    <th key={c} scope="col" className="px-3 py-2 text-start font-medium">
                      {t(`entities.col.${c}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.rows.map((e) => (
                  <tr key={e.id} className="border-t border-line hover:bg-gray-100 dark:hover:bg-gray-800">
                    <td className="px-3 py-2">
                      <Link href={`/entities/${e.id}`} className="font-medium text-brand hover:underline">
                        {e.name}
                      </Link>
                    </td>
                    <td className="px-3 py-2 text-muted">{e.organisation_name}</td>
                    <td className="px-3 py-2">
                      <Badge>{e.country}</Badge>
                    </td>
                    <td className="px-3 py-2 font-mono text-xs">{e.currency}</td>
                    <td className="px-3 py-2">
                      {e.country_pack ? (
                        <Badge tone="success">{e.country_pack}</Badge>
                      ) : (
                        <span className="text-muted">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
