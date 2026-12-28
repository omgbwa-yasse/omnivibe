"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { createElement, useEffect, useState, useSyncExternalStore } from "react";

import { sideCounts } from "@/app/side-counts-action";
import { BarChart3, ChevronRight, Sparkles, PanelLeftClose, PanelLeftOpen, Plus, Settings2, X } from "lucide-react";

import { useT } from "@/i18n/client";
import { drawerStore } from "@/lib/drawer";
import { type MenuItem } from "@/lib/module-menus";
import { path, sideMenuOf } from "@/lib/side-menu";
export { sideMenuOf, type SideMenu } from "@/lib/side-menu";
import { shortLabel } from "@/lib/record-icons";
import { openStore } from "./ai-dock";
import { entryIcon, useModuleMenu } from "./nav-links";

/** Side menu (docs/menu-lateral.md): at most 5 pinned entries (creation included), 1 to 4 sections,
 *  « Statistiques » and « Configuration » at the bottom. Shown only when <html data-nav="side">. */
const FOLD_KEY = "omni-side-folded";
const FOLD_EVENT = "omni-side-folded";
const readFolded = () => {
  try {
    return localStorage.getItem(FOLD_KEY) === "1";
  } catch {
    return false;
  }
};
const onFolded = (fn: () => void) => {
  window.addEventListener(FOLD_EVENT, fn);
  return () => window.removeEventListener(FOLD_EVENT, fn);
};

export function SideNav() {
  const pathname = usePathname();
  const { locale } = useT();
  const en = locale.startsWith("en");
  const items = useModuleMenu(pathname);
  const foldedPref = useSyncExternalStore(onFolded, readFolded, () => false);
  const drawer = useSyncExternalStore(drawerStore.subscribe, drawerStore.get, () => false);
  const folded = foldedPref && !drawer; // the phone drawer is always unfolded
  // The drawer closes when a page opens, and with Escape.
  useEffect(() => {
    drawerStore.set(false);
  }, [pathname]);
  useEffect(() => {
    if (!drawer) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && drawerStore.set(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [drawer]);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  // The AI assistant moves here from the top bar (only when the dock is installed: its top button exists).
  const aiOpen = useSyncExternalStore(openStore.subscribe, openStore.get, () => false);
  const aiHere = useSyncExternalStore(
    onFolded,
    () => !!document.querySelector(".ai-top-btn"),
    () => false,
  );
  const [counts, setCounts] = useState<{ key: string; n: Record<string, number> }>({ key: "", n: {} });
  const wanted = (items ?? []).flatMap((m) => m.children ?? [m]).flatMap((m) => (m.count ? [m.count] : []));
  const countKey = `${pathname}|${wanted.join(",")}`;
  useEffect(() => {
    if (!wanted.length) return;
    let live = true;
    sideCounts(wanted).then((n) => live && setCounts({ key: countKey, n }));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [countKey]);
  if (!items) return null;

  const menu = sideMenuOf(items);
  const all = items.flatMap((m) => m.children ?? [m]);
  const best = all
    .filter((m) => pathname === path(m.href) || pathname.startsWith(`${path(m.href)}/`))
    .sort((a, b) => path(b.href).length - path(a.href).length)[0];
  const label = (m: MenuItem) => (en ? m.en : m.fr);
  const fold = () => {
    try {
      localStorage.setItem(FOLD_KEY, folded ? "0" : "1");
    } catch {}
    window.dispatchEvent(new Event(FOLD_EVENT));
  };

  const entry = (m: MenuItem, Icon = entryIcon(m, label(m), items), sub = false) => {
    const full = label(m);
    return (
      <Link
        key={m.href + full}
        href={m.href}
        title={full}
        aria-current={m === best ? "page" : undefined}
        className={`side-entry flex w-full items-center gap-2.5 rounded-md px-2.5 text-sm whitespace-nowrap ${sub ? "min-h-8 ps-7" : "min-h-9"}`}
      >
        {createElement(Icon, { className: "size-4 shrink-0", "aria-hidden": true })}
        <span className="side-label truncate first-letter:uppercase">{sub ? full : shortLabel(full, m.short)}</span>
        {m.count && counts.n[m.count] ? (
          <span className="side-label ms-auto rounded-full bg-danger px-1.5 text-[11px] leading-5 font-semibold text-white">
            {counts.n[m.count] > 99 ? "99+" : counts.n[m.count]}
          </span>
        ) : null}
      </Link>
    );
  };

  return (
    <>
      {drawer && (
        <button
          type="button"
          aria-label={en ? "Close the menu" : "Fermer le menu"}
          onClick={() => drawerStore.set(false)}
          className="fixed inset-0 z-[1039] bg-black/45 md:hidden"
        />
      )}
      <aside
        id="module-menu"
        aria-label={en ? "Module menu" : "Menu du module"}
        className={`side-nav sticky top-[46px] hidden h-[calc(100dvh-46px)] shrink-0 flex-col gap-0.5 overflow-y-auto border-e border-line bg-surface p-2 md:flex ${folded ? "w-14" : "w-60"}`}
        data-folded={folded || undefined}
        data-drawer={drawer || undefined}
      >
        {/* The app's logo and name are in the top bar: here the AI assistant and the fold button. */}
        <div className={`mb-1 flex items-center gap-1 px-1 py-1 ${folded ? "flex-col" : ""}`}>
          {aiHere && (
            <button
              type="button"
              onClick={() => openStore.set(!aiOpen)}
              aria-expanded={aiOpen}
              aria-controls="ai-dock"
              title={en ? "AI assistant" : "Assistant IA"}
              className={`side-entry flex min-h-9 flex-1 items-center gap-2.5 rounded-md px-2.5 text-sm font-medium ${aiOpen ? "bg-brand-subtle text-brand" : ""}`}
            >
              <Sparkles className="size-4 shrink-0 text-brand" aria-hidden />
              <span className="side-label truncate">{en ? "AI assistant" : "Assistant IA"}</span>
            </button>
          )}
          {!aiHere && <span className="flex-1" />}
          <button
            type="button"
            onClick={drawer ? () => drawerStore.set(false) : fold}
            className={`grid shrink-0 place-items-center rounded-md text-muted hover:bg-brand-subtle ${drawer ? "size-11" : "size-8"}`}
            aria-label={
              drawer
                ? en
                  ? "Close the menu"
                  : "Fermer le menu"
                : folded
                  ? en
                    ? "Expand menu"
                    : "Déplier le menu"
                  : en
                    ? "Collapse menu"
                    : "Replier le menu"
            }
            aria-expanded={drawer ? undefined : !folded}
          >
            {createElement(drawer ? X : folded ? PanelLeftOpen : PanelLeftClose, {
              className: drawer ? "size-5" : "size-4",
              "aria-hidden": true,
            })}
          </button>
        </div>

        {menu.pinned.map((m) => entry(m))}
        {menu.create && (
          <Link
            href={menu.create.href}
            title={label(menu.create)}
            className="btn-primary my-1.5 flex min-h-9 items-center justify-center gap-1.5 text-sm"
          >
            <Plus className="size-4 shrink-0" aria-hidden />
            <span className="side-label truncate">{label(menu.create)}</span>
          </Link>
        )}

        {menu.groups.length > 0 && <hr className="my-2 border-line" />}
        {menu.groups.map((g) => {
          const key = g.label.href + label(g.label);
          const shown = open[key] ?? g.items.includes(best);
          return (
            <div key={key} className="side-group">
              <button
                type="button"
                aria-expanded={shown}
                onClick={() => setOpen({ ...open, [key]: !shown })}
                className="flex min-h-8 w-full items-center gap-1.5 rounded-md px-2.5 text-start text-xs font-semibold text-muted hover:bg-brand-subtle"
              >
                <ChevronRight
                  className={`size-3.5 shrink-0 transition-transform ${shown ? "rotate-90" : ""}`}
                  aria-hidden
                />
                <span className="truncate first-letter:uppercase">{label(g.label)}</span>
              </button>
              {shown && g.items.map((m) => entry(m, entryIcon(m, label(m), items), true))}
            </div>
          );
        })}

        {(menu.stats || menu.config) && (
          <div className="mt-auto pt-2">
            <hr className="mb-2 border-line" />
            {menu.stats && entry(menu.stats, BarChart3)}
            {menu.config &&
              (menu.config.children ? (
                <div className="side-group">
                  {entry({ ...menu.config, children: undefined }, Settings2)}
                  {menu.config.children.includes(best) &&
                    menu.config.children.map((m) => entry(m, entryIcon(m, label(m), items), true))}
                </div>
              ) : (
                entry(menu.config, Settings2)
              ))}
          </div>
        )}
      </aside>
    </>
  );
}
