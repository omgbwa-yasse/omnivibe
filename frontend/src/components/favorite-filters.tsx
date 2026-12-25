"use client";

import { Star, Trash2 } from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useRef, useSyncExternalStore } from "react";

import { useT } from "@/i18n/client";

/**
 * Saved searches ("favorites", as in  ): the filters and search of a list, saved under a name
 * and reopened in one click. Kept per browser, per list page, like the pinned apps (pins.ts).
 */
type Favorite = { name: string; query: string };

export const MAX_FAVORITES = 20;
const KEY = "omni.favorite-filters";
const EVENT = "omni:favorite-filters";
const EMPTY: Record<string, Favorite[]> = {};

let cache: { raw: string | null; value: Record<string, Favorite[]> } = { raw: null, value: EMPTY };

function read(): Record<string, Favorite[]> {
  const raw = window.localStorage.getItem(KEY);
  if (raw !== cache.raw) {
    let value = EMPTY;
    try {
      const parsed = raw ? JSON.parse(raw) : null;
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) value = parsed;
    } catch {
      value = EMPTY;
    }
    cache = { raw, value };
  }
  return cache.value;
}

function write(value: Record<string, Favorite[]>) {
  window.localStorage.setItem(KEY, JSON.stringify(value));
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(cb: () => void) {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

/** The current search, without the page number: a favorite reopens the list from its start. */
function currentQuery(params: URLSearchParams): string {
  const p = new URLSearchParams(params);
  p.delete("page");
  p.sort();
  return p.toString();
}

export function FavoriteFilters() {
  const { t } = useT();
  const path = usePathname();
  const params = useSearchParams();
  const all = useSyncExternalStore(subscribe, read, () => EMPTY);
  const menu = useRef<HTMLDetailsElement>(null);
  const mine = all[path] ?? [];
  const query = currentQuery(new URLSearchParams(params.toString()));
  const saved = mine.find((f) => f.query === query);

  const save = () => {
    const name = window.prompt(t("favorites.namePrompt"))?.trim();
    if (!name) return;
    const next = [...mine.filter((f) => f.name !== name && f.query !== query), { name, query }];
    write({ ...read(), [path]: next.slice(-MAX_FAVORITES) });
  };
  const remove = (fav: Favorite) => write({ ...read(), [path]: mine.filter((f) => f !== fav) });

  return (
    <details ref={menu} className="relative">
      <summary
        className={`btn-secondary cursor-pointer list-none ${saved ? "text-brand" : ""}`}
        aria-label={t("favorites.title")}
        data-hotkey="f"
      >
        <Star className={`size-4 ${saved ? "fill-current" : ""}`} aria-hidden />
        <span className="hidden sm:inline">{saved ? saved.name : t("favorites.title")}</span>
      </summary>
      <div className="absolute end-0 z-30 mt-1 flex w-64 flex-col gap-0.5 rounded-md border border-line bg-surface p-1 shadow-md">
        {mine.length === 0 && <p className="px-3 py-2 text-sm text-muted">{t("favorites.empty")}</p>}
        {mine.map((f) => (
          <div key={f.name} className="flex items-center gap-1">
            <Link
              href={f.query ? `${path}?${f.query}` : path}
              aria-current={f.query === query ? "page" : undefined}
              onClick={() => menu.current?.removeAttribute("open")}
              className={`flex-1 truncate rounded-md px-3 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800 ${f.query === query ? "font-medium text-brand" : ""}`}
            >
              {f.name}
            </Link>
            <button
              type="button"
              onClick={() => remove(f)}
              className="rounded-md p-1.5 text-muted hover:text-danger"
              aria-label={t("favorites.remove", { name: f.name })}
            >
              <Trash2 className="size-3.5" aria-hidden />
            </button>
          </div>
        ))}
        <div className="mt-1 border-t border-line pt-1">
          <button
            type="button"
            onClick={save}
            disabled={!query || !!saved}
            className="w-full rounded-md px-3 py-1.5 text-start text-sm font-medium text-brand hover:bg-gray-100 disabled:text-muted disabled:hover:bg-transparent dark:hover:bg-gray-800"
          >
            {t("favorites.save")}
          </button>
          {!query && <p className="px-3 pb-1.5 text-xs text-muted">{t("favorites.hint")}</p>}
        </div>
      </div>
    </details>
  );
}
