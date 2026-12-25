import type { Metadata } from "next";
import Link from "next/link";
import { Search } from "lucide-react";

import { getT } from "@/i18n/server";
import { portalFetch, type Facets, type Home, type SearchResult } from "@/lib/portal";

import { UnitCard } from "./unit-card";

type Params = { entity: string };
type Query = Record<string, string | undefined>;

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const { entity } = await params;
  const home = await portalFetch<Home>(entity, "/home").catch(() => null);
  return { title: home?.title ?? "Archives" };
}

export default async function PortalHome({
  params,
  searchParams,
}: {
  params: Promise<Params>;
  searchParams: Promise<Query>;
}) {
  const { entity } = await params;
  const q = await searchParams;
  const { t } = await getT();
  const searching = Object.keys(q).some((k) =>
    ["q", "level", "creator", "term", "medium", "files", "from", "to", "fonds"].includes(k),
  );
  const [home, facets] = await Promise.all([
    portalFetch<Home>(entity, "/home"),
    portalFetch<Facets>(entity, "/facets"),
  ]);
  const qs = new URLSearchParams(Object.entries(q).filter(([, v]) => v) as [string, string][]);
  const result = searching ? await portalFetch<SearchResult>(entity, `/search?${qs}`) : null;
  const pages = result ? Math.ceil(result.count / result.page_size) : 0;
  const pageLink = (n: number) => {
    const p = new URLSearchParams(qs);
    p.set("page", String(n));
    return `/portal/${entity}?${p}`;
  };
  return (
    <div className="flex flex-col gap-6">
      {!searching && <p className="text-base">{home.intro}</p>}
      <form role="search" className="card grid gap-3 p-4 md:grid-cols-4" action={`/portal/${entity}`}>
        <label className="md:col-span-4">
          <span className="sr-only">{t("portal.searchLabel")}</span>
          <input name="q" defaultValue={q.q ?? ""} className="input" placeholder={t("portal.searchPlaceholder")} />
        </label>
        <select name="level" defaultValue={q.level ?? ""} className="input" aria-label={t("portal.level")}>
          <option value="">{t("portal.anyLevel")}</option>
          {facets.levels.map((l) => (
            <option key={l.code} value={l.code}>
              {l.name}
            </option>
          ))}
        </select>
        <select name="creator" defaultValue={q.creator ?? ""} className="input" aria-label={t("portal.creator")}>
          <option value="">{t("portal.anyCreator")}</option>
          {facets.creators.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <select name="medium" defaultValue={q.medium ?? ""} className="input" aria-label={t("portal.medium")}>
          <option value="">{t("portal.anyMedium")}</option>
          {facets.media.map((m) => (
            <option key={m.code} value={m.code}>
              {m.name}
            </option>
          ))}
        </select>
        <div className="flex items-center gap-2">
          <input
            name="from"
            type="number"
            defaultValue={q.from ?? ""}
            className="input w-24"
            aria-label={t("portal.from")}
            placeholder={t("portal.from")}
          />
          <input
            name="to"
            type="number"
            defaultValue={q.to ?? ""}
            className="input w-24"
            aria-label={t("portal.to")}
            placeholder={t("portal.to")}
          />
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="files" value="1" defaultChecked={q.files === "1"} /> {t("portal.withFiles")}
        </label>
        <button type="submit" className="btn-primary justify-center md:col-start-4">
          <Search className="size-4" aria-hidden /> {t("portal.search")}
        </button>
      </form>

      {result ? (
        <section aria-live="polite">
          <h1 className="mb-3 text-lg font-medium">{t("portal.results", { count: result.count })}</h1>
          {result.count === 0 ? (
            <p className="text-muted">{t("portal.noResult")}</p>
          ) : (
            <ul className="flex flex-col gap-3">
              {result.results.map((c) => (
                <UnitCard key={c.id} entity={entity} card={c} />
              ))}
            </ul>
          )}
          {pages > 1 && (
            <nav className="mt-4 flex gap-2" aria-label={t("portal.pagination")}>
              {Array.from({ length: Math.min(pages, 20) }, (_, i) => i + 1).map((n) => (
                <Link
                  key={n}
                  href={pageLink(n)}
                  aria-current={n === result.page ? "page" : undefined}
                  className={n === result.page ? "btn-primary" : "btn"}
                >
                  {n}
                </Link>
              ))}
            </nav>
          )}
        </section>
      ) : (
        <>
          {home.featured.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-medium">{t("portal.featured")}</h2>
              <ul className="grid gap-3 md:grid-cols-2">
                {home.featured.map((c) => (
                  <UnitCard key={c.id} entity={entity} card={c} />
                ))}
              </ul>
            </section>
          )}
          <section>
            <h2 className="mb-3 text-lg font-medium">{t("portal.fonds")}</h2>
            {home.fonds.length === 0 ? (
              <p className="text-muted">{t("portal.noFonds")}</p>
            ) : (
              <ul className="grid gap-3 md:grid-cols-2">
                {home.fonds.map((c) => (
                  <UnitCard key={c.id} entity={entity} card={c} />
                ))}
              </ul>
            )}
          </section>
          {home.news.length > 0 && (
            <section>
              <h2 className="mb-3 text-lg font-medium">{t("portal.news")}</h2>
              <ul className="flex flex-col gap-3">
                {home.news.map((n) => (
                  <li key={n.title + n.date} className="card p-4">
                    <p className="font-medium">{n.title}</p>
                    <p className="text-xs text-muted">{n.date}</p>
                    <p className="mt-1 whitespace-pre-line text-sm">{n.body}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
