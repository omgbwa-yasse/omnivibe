"use client";

import { usePathname } from "next/navigation";

import { LayoutGrid } from "lucide-react";

import { AppLogo } from "@/components/app-logo";
import { APP_COLORS } from "@/lib/app-colors";
import { APP_ICONS } from "@/lib/app-icons";
import { MODULE_HREF } from "@/lib/module-routes";
import { menuOf } from "@/lib/module-menus";
import { appName } from "@/lib/nav-labels";
import { useT } from "@/i18n/client";

/** Base modules by their screen (longest first, so /sales-stock does not match /sales). */
const ROUTES = Object.entries(MODULE_HREF).sort((a, b) => b[1].length - a[1].length);

/** Module open at `pathname`: /apps/<module>, or a base module screen. */
export function moduleAt(pathname: string): string | undefined {
  const app = /^\/apps\/([a-z_]+)/.exec(pathname)?.[1];
  if (app) return app;
  if (pathname === "/statistics" || pathname.startsWith("/statistics/")) return "statistics";
  return ROUTES.find(([, href]) => href !== "/" && (pathname === href || pathname.startsWith(`${href}/`)))?.[0];
}

/** The top bar takes the colour of the open module's logo (the theme colour elsewhere). */
export function ModuleBarColor() {
  const pathname = usePathname() ?? "";
  const m = moduleAt(pathname);
  const color = m ? APP_COLORS[m] : undefined;
  if (!color) return null;
  return <style>{`.topbar{background:${color}}`}</style>;
}

/** Icon before « Omni » in the top bar: the open application's logo, twice the usual size; the app grid elsewhere. */
export function BrandIcon() {
  const m = moduleAt(usePathname() ?? "");
  if (m && APP_ICONS.has(m)) return <AppLogo name={m} className="size-10" />;
  return <LayoutGrid className="size-5" aria-hidden strokeWidth={2} />;
}

/** Name after the logo in the top bar: the open application's name, « Omni » elsewhere. */
export function BrandName() {
  const pathname = usePathname() ?? "";
  const { t, locale } = useT();
  const en = locale.startsWith("en");
  const m = moduleAt(pathname);
  if (!m) return <span>Omni</span>;
  const base = menuOf(pathname);
  const name = /^\/apps\//.test(pathname) ? appName(m, t, en) : base ? (en ? base.en : base.fr) : appName(m, t, en);
  return (
    <span className="max-w-56 truncate" title={name}>
      {name}
    </span>
  );
}
