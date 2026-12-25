"use client";

import { usePathname } from "next/navigation";
import { Search } from "lucide-react";

import { useT } from "@/i18n/client";
import { MODULE_HREF } from "@/lib/module-routes";
import { appName } from "@/lib/nav-labels";

/** App whose screens `path` belongs to: /apps/<module>/…, or a base module's own route (/mail, /hr…). */
export function moduleOfPath(path: string): string | null {
  const m = path.match(/^\/apps\/([a-z0-9_]+)/);
  if (m) return m[1];
  let best: [string, number] | null = null;
  for (const [mod, href] of Object.entries(MODULE_HREF)) {
    if ((path === href || path.startsWith(href + "/")) && (!best || href.length > best[1])) best = [mod, href.length];
  }
  return best && !["statistics", "search"].includes(best[0]) ? best[0] : null;
}

/** Module 122 — the top bar search: inside an app it searches that app only, elsewhere every app. */
export function SearchBox() {
  const path = usePathname();
  const { t, locale } = useT();
  const mod = moduleOfPath(path);
  const name = mod ? appName(mod, t, locale === "en") : null;
  const placeholder = name ? `${t("search.inApp", { app: name })}` : t("search.placeholder");
  return (
    <form action="/search" role="search" className="relative hidden md:block">
      <label htmlFor="global-search" className="sr-only">
        {name ? t("search.inApp", { app: name }) : t("search.label")}
      </label>
      <Search className="pointer-events-none absolute start-2 top-1/2 size-4 -translate-y-1/2 text-muted" aria-hidden />
      {mod && <input type="hidden" name="module" value={mod} />}
      <input
        id="global-search"
        name="q"
        type="search"
        minLength={2}
        placeholder={placeholder}
        title={placeholder}
        className="input h-8 w-56 ps-8 text-sm"
      />
    </form>
  );
}
