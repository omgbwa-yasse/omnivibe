import type { Metadata } from "next";
import Link from "next/link";
import { X } from "lucide-react";

import { ModuleIcon } from "@/components/module-icon";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { globalSearch } from "@/lib/api";
import { appName as nameOfApp } from "@/lib/nav-labels";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("search.title") };
}

/** Module 122 — one query across every loaded module; each module filters by its own rights. */
export default async function SearchPage({ searchParams }: { searchParams: Promise<{ q?: string; module?: string }> }) {
  const sp = await searchParams;
  const q = (sp.q ?? "").trim();
  const { t, locale } = await getT();
  let data: Awaited<ReturnType<typeof globalSearch>> | null = null;
  if (q.length >= 2) {
    try {
      data = await globalSearch(q, sp.module);
    } catch (error) {
      return <ApiErrorState error={error} />;
    }
  }
  const groups = Object.entries(data?.results ?? {});
  const appName = (m: string) => nameOfApp(m, t, locale === "en", t(`apps.${m}`, { defaultValue: m }));

  return (
    <>
      <ControlPanel
        favorites
        crumbs={
          sp.module
            ? [{ label: t("search.title"), href: `/search?q=${encodeURIComponent(q)}` }, { label: appName(sp.module) }]
            : [{ label: t("search.title") }]
        }
      >
        <form action="/search" role="search" className="flex gap-2">
          <label htmlFor="search-page-q" className="sr-only">
            {t("search.label")}
          </label>
          <input
            id="search-page-q"
            name="q"
            type="search"
            defaultValue={q}
            minLength={2}
            className="input w-72"
            placeholder={t("search.placeholder")}
          />
          {sp.module && <input type="hidden" name="module" value={sp.module} />}
          <ConfirmButton className="btn-primary">{t("search.submit")}</ConfirmButton>
        </form>
        {sp.module && (
          <Link
            href={`/search?q=${encodeURIComponent(q)}`}
            className="inline-flex items-center gap-1 rounded-full border border-line bg-canvas px-3 py-1 text-sm hover:border-brand"
            title={t("search.everywhere")}
          >
            {t("search.inScope")} : {appName(sp.module)}
            <X className="size-3.5" aria-label={t("search.everywhere")} />
          </Link>
        )}
      </ControlPanel>
      <div className="mx-auto grid max-w-[900px] gap-4 p-4">
        {q.length < 2 ? (
          <EmptyState title={t("search.tooShort")} />
        ) : groups.length === 0 ? (
          <EmptyState title={t("search.none", { q })} />
        ) : (
          groups.map(([module, hits]) => (
            <section key={module} className="card p-4" aria-labelledby={`g-${module}`}>
              <h2 id={`g-${module}`} className="mb-2 flex items-center gap-2 font-semibold">
                <ModuleIcon name={module} /> {appName(module)}
                {!sp.module && hits.length >= 5 && (
                  <Link
                    href={`/search?q=${encodeURIComponent(q)}&module=${module}`}
                    className="ms-auto text-sm font-normal text-brand hover:underline"
                  >
                    {t("search.more")}
                  </Link>
                )}
              </h2>
              <ul className="divide-y divide-line">
                {hits.map((h) => (
                  <li key={`${h.type}-${h.id}`}>
                    <Link href={h.link} className="block py-2 hover:underline">
                      <span className="font-medium">{h.title}</span>
                      {h.subtitle && <span className="block text-sm text-muted">{h.subtitle}</span>}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ))
        )}
      </div>
    </>
  );
}
