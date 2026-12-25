"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createElement, useEffect, useLayoutEffect, useRef, useState, type ReactNode, type RefObject } from "react";
import { ChevronDown, House, Search, ShoppingBag } from "lucide-react";
import { appMenu } from "@/app/apps/menu-action";
import { menuOf, type MenuItem } from "@/lib/module-menus";
import { APP_ICONS } from "@/lib/app-icons";
import { AppLogo } from "./app-logo";
import { moduleIcon, recordIcon, shortLabel } from "@/lib/record-icons";
import { MODULE_HREF } from "@/lib/module-routes";
import {
  Archive,
  BarChart3,
  BadgeCheck,
  Blocks,
  BookOpenCheck,
  Banknote,
  GraduationCap,
  Briefcase,
  HardHat,
  Building2,
  CalendarClock,
  CalendarDays,
  CalendarRange,
  ClipboardCheck,
  ShieldCheck,
  FolderKanban,
  History,
  Home,
  IdCard,
  Landmark,
  LayoutDashboard,
  LayoutGrid,
  LifeBuoy,
  ListChecks,
  Network,
  Package,
  Percent,
  Pin,
  Scale,
  ScrollText,
  Settings2,
  Shapes,
  Sparkles,
  Truck,
  UserCog,
  Users,
  Wrench,
  type LucideIcon,
  PieChart,
  Landmark as BudgetIcon,
  Armchair as AssetIcon,
  HandCoins as PaymentIcon,
  BellRing as CollectionIcon,
} from "lucide-react";

import { useT } from "@/i18n/client";

import { MAX_PINS, togglePin, usePins } from "./pins";

// `label` / `short` are i18n keys.
export const LINKS: { href: string; label: string; short: string; icon: LucideIcon }[] = [
  { href: "/", label: "nav.apps", short: "nav.apps", icon: LayoutGrid },
  { href: "/mail", label: "nav.mail", short: "nav.mailShort", icon: ScrollText },
  { href: "/tasks", label: "nav.tasks", short: "nav.tasks", icon: ListChecks },
  { href: "/maintenance", label: "nav.maintenance", short: "nav.maintenance", icon: Wrench },
  { href: "/helpdesk", label: "nav.helpdesk", short: "nav.helpdesk", icon: LifeBuoy },
  { href: "/dashboards", label: "nav.dashboards", short: "nav.dashboards", icon: LayoutDashboard },
  { href: "/statistics", label: "nav.statistics", short: "nav.statistics", icon: BarChart3 },
  { href: "/quality", label: "nav.quality", short: "nav.quality", icon: BadgeCheck },
  { href: "/field", label: "nav.field", short: "nav.field", icon: Truck },
  { href: "/legal", label: "nav.legal", short: "nav.legal", icon: Scale },
  { href: "/internal-audit", label: "nav.internalAudit", short: "nav.internalAudit", icon: ClipboardCheck },
  { href: "/privacy", label: "nav.privacy", short: "nav.privacy", icon: ShieldCheck },
  { href: "/fleet", label: "nav.fleet", short: "nav.fleet", icon: Package },
  { href: "/hr", label: "nav.hr", short: "nav.hrShort", icon: IdCard },
  { href: "/attendance", label: "nav.attendance", short: "nav.attendanceShort", icon: CalendarClock },
  { href: "/shifts", label: "nav.shifts", short: "nav.shiftsShort", icon: CalendarRange },
  { href: "/payroll", label: "nav.payroll", short: "nav.payrollShort", icon: Banknote },
  { href: "/training", label: "nav.training", short: "nav.trainingShort", icon: GraduationCap },
  { href: "/recruitment", label: "nav.recruitment", short: "nav.recruitmentShort", icon: Briefcase },
  { href: "/ohs", label: "nav.ohs", short: "nav.ohsShort", icon: HardHat },
  { href: "/projects", label: "nav.projects", short: "nav.projects", icon: FolderKanban },
  { href: "/calendar", label: "nav.calendar", short: "nav.calendar", icon: CalendarDays },
  { href: "/contacts", label: "nav.contacts", short: "nav.contacts", icon: Users },
  { href: "/archives", label: "nav.archives", short: "nav.archives", icon: Archive },
  { href: "/products", label: "nav.products", short: "nav.products", icon: Package },
  { href: "/assistant", label: "nav.assistant", short: "nav.assistant", icon: Sparkles },
  { href: "/studio", label: "nav.studio", short: "nav.studio", icon: Shapes },
  { href: "/accounting", label: "nav.accounting", short: "nav.accounting", icon: BookOpenCheck },
  { href: "/taxes", label: "nav.taxes", short: "nav.taxes", icon: Percent },
  { href: "/treasury", label: "nav.treasury", short: "nav.treasury", icon: Landmark },
  { href: "/analytic", label: "nav.analytic", short: "nav.analytic", icon: PieChart },
  { href: "/budgets", label: "nav.budgets", short: "nav.budgets", icon: BudgetIcon },
  { href: "/fixed-assets", label: "nav.fixedAssets", short: "nav.fixedAssets", icon: AssetIcon },
  { href: "/payments", label: "nav.payments", short: "nav.payments", icon: PaymentIcon },
  { href: "/collections", label: "nav.collections", short: "nav.collections", icon: CollectionIcon },
  { href: "/organization", label: "nav.organization", short: "nav.organizationShort", icon: Network },
  { href: "/users", label: "nav.users", short: "nav.users", icon: UserCog },
  { href: "/audit", label: "nav.audit", short: "nav.audit", icon: History },
  { href: "/entities", label: "nav.entities", short: "nav.entities", icon: Building2 },
  { href: "/modules", label: "nav.modules", short: "nav.modules", icon: Blocks },
  { href: "/settings", label: "nav.settings", short: "nav.settings", icon: Settings2 },
];

const isActive = (pathname: string, href: string) =>
  href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`);

const NAME_OF = Object.fromEntries(Object.entries(MODULE_HREF).map(([m, h]) => [h, m]));

/** Small launcher icon of the app at `href` (or module `name`), if one was generated. */
function TopIcon({ href, name, className = "size-5" }: { href?: string; name?: string; className?: string }) {
  const m = name ?? (href ? NAME_OF[href] : undefined);
  if (!m) return null;
  if (!APP_ICONS.has(m)) {
    return createElement(moduleIcon(m), { className: `${className} shrink-0`, "aria-hidden": true });
  }
  return <AppLogo name={m} className={`${className} rounded`} />;
}

/** Sections of the module open at `pathname` (static map, or the schema of an /apps module); null elsewhere. */
function useModuleMenu(pathname: string): MenuItem[] | null {
  const app = /^\/apps\/([a-z_]+)/.exec(pathname)?.[1] ?? null;
  const [loaded, setLoaded] = useState<{ app: string; items: MenuItem[] } | null>(null);
  useEffect(() => {
    if (!app || loaded?.app === app) return;
    let live = true;
    appMenu(app).then((items) => live && setLoaded({ app, items }));
    return () => {
      live = false;
    };
  }, [app, loaded?.app]);
  if (app) return loaded?.app === app && loaded.items.length ? loaded.items : null;
  const menu = menuOf(pathname);
  return menu ? withStats(menu) : null;
}

/** Static menu of a base module + « Statistiques » (cached: the same array on every render). */
const STATS_MENUS = new WeakMap<object, MenuItem[]>();
function withStats(menu: NonNullable<ReturnType<typeof menuOf>>): MenuItem[] {
  let items = STATS_MENUS.get(menu);
  if (!items) {
    const name = NAME_OF[menu.prefix];
    items = name
      ? [
          ...menu.items,
          { href: `/statistics?module=${name}`, fr: "Statistiques", en: "Statistics", slug: "statistics" },
        ]
      : menu.items;
    STATS_MENUS.set(menu, items);
  }
  return items;
}

const VISIBLE = 6;

/** Icon of a menu entry: explicit slug/icon, else guessed from the last path segment; the module root is « Accueil ». */
function entryIcon(m: MenuItem, full: string, items: MenuItem[]) {
  if (m.slug === "home" || (!m.slug && m === items[0] && !m.href.split("?")[0].slice(1).includes("/"))) return House;
  const slug = m.slug ?? m.href.split("?")[0].split("/").filter(Boolean).pop() ?? "";
  return recordIcon({ slug, label_plural: full, icon: m.icon });
}

function MoreMenu({
  items,
  all,
  best,
  locale,
  label,
  icon,
}: {
  items: MenuItem[];
  all: MenuItem[];
  best?: MenuItem;
  locale: string;
  /**   section title; default « Plus ». */
  label?: string;
  icon?: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  const [at, setAt] = useState(pathname);
  if (at !== pathname) {
    setAt(pathname);
    setOpen(false);
  }
  const en = locale.startsWith("en");
  // A section entry opens its own entries; « Plus » lists the hidden ones, sections unfolded.
  const flat = items.flatMap((m) => m.children ?? [m]);
  const current = flat.includes(best as MenuItem);
  return (
    <div className="relative" onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setOpen(false)}>
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="menu"
        aria-current={current ? "page" : undefined}
        className="nav-entry flex items-center gap-1 rounded-md px-2.5 py-1.5 text-sm font-medium whitespace-nowrap"
        onClick={() => setOpen(!open)}
      >
        {icon}
        {label ?? (en ? "More" : "Plus")} <ChevronDown className="size-4" aria-hidden />
      </button>
      {open && (
        <ul
          role="menu"
          className={`absolute ${label ? "start-0" : "end-0"} top-full z-[1040] mt-1 max-h-[70vh] w-72 overflow-y-auto rounded-md border border-line bg-surface p-1 text-fg shadow-lg`}
        >
          {flat.map((m) => {
            const full = en ? m.en : m.fr;
            const Icon = entryIcon(m, full, all);
            return (
              <li key={m.href} role="none">
                <Link
                  role="menuitem"
                  href={m.href}
                  aria-current={m === best ? "page" : undefined}
                  className={`flex items-center gap-2 rounded px-2 py-1.5 text-sm hover:bg-brand-subtle ${m === best ? "font-semibold text-brand" : ""}`}
                >
                  {createElement(Icon, { className: "size-4 shrink-0 text-brand", "aria-hidden": true })}
                  <span className="first-letter:uppercase">{full}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

/** How many entries fit in `nav`: starts at VISIBLE, drops one per render while the bar overflows, resets on resize. */
function useFit(nav: RefObject<HTMLElement | null>, items: MenuItem[]) {
  const [fit, setFit] = useState({ items, count: VISIBLE });
  if (fit.items !== items) setFit({ items, count: VISIBLE });
  useLayoutEffect(() => {
    const id = requestAnimationFrame(() => {
      const el = nav.current;
      if (el && el.scrollWidth > el.clientWidth + 1) setFit((f) => (f.count > 1 ? { ...f, count: f.count - 1 } : f));
    });
    return () => cancelAnimationFrame(id);
  }, [fit, nav]);
  useEffect(() => {
    const el = nav.current;
    if (!el) return;
    let w = el.clientWidth;
    const ro = new ResizeObserver(() => {
      if (el.clientWidth > w + 40) setFit((f) => ({ ...f, count: VISIBLE }));
      w = el.clientWidth;
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, [nav]);
  return Math.min(fit.count, items.length);
}

function ModuleSections({
  items,
  pathname,
  locale,
  nav,
}: {
  items: MenuItem[];
  pathname: string;
  locale: string;
  nav: RefObject<HTMLElement | null>;
}) {
  const shown = useFit(nav, items);
  const path = (h: string) => h.split("?")[0];
  const best = items
    .flatMap((m) => m.children ?? [m])
    .filter((m) => pathname === path(m.href) || pathname.startsWith(`${path(m.href)}/`))
    .sort((a, b) => path(b.href).length - path(a.href).length)[0];
  return (
    <>
      {/* Hick / Miller: a few short entries, the rest behind « Plus » — no more horizontal scrollbar. */}
      {items.slice(0, shown).map((m) => {
        const full = locale.startsWith("en") ? m.en : m.fr;
        const Icon = entryIcon(m, full, items);
        if (m.children)
          return (
            <MoreMenu
              key={m.href}
              items={m.children}
              all={items}
              best={best}
              locale={locale}
              label={shortLabel(full, m.short)}
              icon={createElement(Icon, { className: "size-4 shrink-0", "aria-hidden": true })}
            />
          );
        return (
          <Link
            key={m.href}
            href={m.href}
            title={full}
            aria-current={m === best ? "page" : undefined}
            className="nav-entry flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm font-medium whitespace-nowrap"
          >
            {createElement(Icon, { className: "size-4 shrink-0", "aria-hidden": true })}
            {shortLabel(full, m.short)}
          </Link>
        );
      })}
      {items.length > shown && <MoreMenu items={items.slice(shown)} all={items} best={best} locale={locale} />}
    </>
  );
}

/** Top navigation from md up; a bottom tab bar on phones (design.md §8, xs). */
/** `hidden`: hrefs of modules switched off for the current entity (module 3). */
export function NavLinks({ hidden = [] }: { hidden?: string[] }) {
  const pathname = usePathname();
  const { t, locale } = useT();
  const pins = usePins();
  const pinned = pins
    .map((href) => LINKS.find((l) => l.href === href))
    .filter((l): l is (typeof LINKS)[number] => !!l && !hidden.includes(l.href))
    .slice(0, MAX_PINS);
  const sections = useModuleMenu(pathname);
  const navRef = useRef<HTMLElement>(null);
  return (
    <>
      <nav
        ref={navRef}
        aria-label={t("nav.main")}
        className={`ms-4 hidden min-w-0 gap-1 md:flex ${sections ? "" : "overflow-x-auto"}`}
      >
        {sections && <ModuleSections items={sections} pathname={pathname} locale={locale} nav={navRef} />}
        {!sections &&
          pinned.map((l) => {
            const active = isActive(pathname, l.href);
            return (
              <Link
                key={l.href}
                href={l.href}
                aria-current={active ? "page" : undefined}
                className="nav-entry flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-sm font-medium whitespace-nowrap"
              >
                <TopIcon href={l.href} />
                {t(l.label)}
              </Link>
            );
          })}
      </nav>

      <nav
        aria-label={t("nav.main")}
        className="fixed inset-x-0 bottom-0 z-[1030] grid grid-cols-5 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
      >
        {/* Phones: the five daily screens; entities and modules are in the account menu. */}
        {[{ href: "/", label: "nav.home", short: "nav.home", icon: Home }, ...pinned.slice(0, 4)].map((l) => {
          const active = isActive(pathname, l.href);
          const Icon = l.icon;
          return (
            <Link
              key={l.href}
              href={l.href}
              aria-current={active ? "page" : undefined}
              className={`flex min-h-14 flex-col items-center justify-center gap-0.5 text-[11px] font-medium ${active ? "text-brand" : "text-muted"}`}
            >
              {APP_ICONS.has(NAME_OF[l.href] ?? "") ? (
                <TopIcon href={l.href} className={`size-6 ${active ? "ring-2 ring-brand" : ""}`} />
              ) : (
                <Icon className="size-5" aria-hidden />
              )}
              <span className="max-w-full truncate px-1">{t(l.short)}</span>
            </Link>
          );
        })}
      </nav>
    </>
  );
}

export type HomeApp = { name: string; label: string; href: string | null };

/** Home page: every application of the registry by category; working ones open and can be pinned to the top
 *  bar (MAX_PINS at most), the others are greyed out. */
/** Lower case without accents, so « compta » finds « Comptabilité » and « ecole » finds « École ». */
const fold = (v: string) =>
  v
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();

export function AppGrid({
  title,
  groups,
}: {
  title: string;
  groups: { key: string; title: string; apps: HomeApp[] }[];
}) {
  const { t } = useT();
  const pins = usePins();
  const full = pins.length >= MAX_PINS;
  const router = useRouter();
  const [query, setQuery] = useState("");
  const labelOf = (a: HomeApp) => {
    const link = a.href ? LINKS.find((l) => l.href === a.href) : undefined;
    return link ? t(link.label) : a.label;
  };
  const words = fold(query).split(/\s+/).filter(Boolean);
  const shown = groups
    .map((g) => ({
      ...g,
      apps: words.length
        ? g.apps.filter((a) => {
            const text = fold(`${labelOf(a)} ${g.title}`);
            return words.every((w) => text.includes(w));
          })
        : g.apps,
    }))
    .filter((g) => g.apps.length);
  const first = shown.flatMap((g) => g.apps).find((a) => a.href);
  return (
    <>
      <div className="mb-2 flex flex-wrap items-center gap-x-6 gap-y-3">
        <h2 className="text-2xl font-medium">{title}</h2>
        <div role="search" className="relative w-full max-w-sm">
          <Search
            className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted"
            aria-hidden
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && first?.href) router.push(first.href);
              if (e.key === "Escape") setQuery("");
            }}
            placeholder={t("nav.searchApps", { defaultValue: "Rechercher une application…" })}
            aria-label={t("nav.searchApps", { defaultValue: "Rechercher une application…" })}
            autoComplete="off"
            className="input w-full ps-9"
          />
        </div>
        <Link href="/marketplace" className="btn-secondary ms-auto flex items-center gap-2">
          <ShoppingBag className="size-4" aria-hidden />
          {t("nav.marketplace")}
        </Link>
      </div>
      <p className="mb-6 text-sm text-muted">{t("nav.pinHint", { count: pins.length, max: MAX_PINS })}</p>
      {words.length > 0 && (
        <p className="sr-only" role="status">
          {shown.reduce((n, g) => n + g.apps.length, 0)} {t("home.applications")}
        </p>
      )}
      {shown.length === 0 && (
        <p className="mb-8 text-muted">
          {t("nav.noApp", { defaultValue: "Aucune application ne correspond à « {{q}} ».", q: query })}
        </p>
      )}
      {shown.map((g) => (
        <section key={g.key} className="mb-8" aria-labelledby={`cat-${g.key}`}>
          <h3 id={`cat-${g.key}`} className="mb-3 text-xs font-medium tracking-wide text-muted uppercase">
            {g.title}
          </h3>
          <ul className="flex flex-wrap justify-start gap-3">
            {g.apps.map((a) => {
              const href = a.href;
              const link = href ? LINKS.find((l) => l.href === href) : undefined;
              const Icon = link?.icon ?? moduleIcon(a.name);
              const label = labelOf(a);
              if (!href) {
                return (
                  <li
                    key={a.name}
                    className="card flex h-full w-36 flex-col items-center gap-2 p-3 text-center opacity-50 grayscale"
                  >
                    {APP_ICONS.has(a.name) ? (
                      <AppLogo name={a.name} className="size-14 drop-shadow-sm" />
                    ) : (
                      <span className="grid size-12 place-items-center rounded-xl bg-gray-100 text-muted dark:bg-gray-800">
                        <Icon className="size-6" aria-hidden />
                      </span>
                    )}
                    <span className="text-sm font-medium text-muted">{label}</span>
                    <span className="text-xs text-muted">{t("home.soon")}</span>
                  </li>
                );
              }
              const on = pins.includes(href);
              return (
                <li key={a.name} className="card relative flex h-full w-36 flex-col items-center gap-2 p-3 text-center">
                  <Link href={href} className="flex flex-col items-center gap-2 after:absolute after:inset-0">
                    {APP_ICONS.has(a.name) ? (
                      <AppLogo name={a.name} className="size-14 drop-shadow-sm" />
                    ) : (
                      <span className="grid size-12 place-items-center rounded-xl bg-brand-subtle text-brand">
                        <Icon className="size-6" aria-hidden />
                      </span>
                    )}
                    <span className="text-sm font-medium">{label}</span>
                  </Link>
                  <button
                    type="button"
                    aria-pressed={on}
                    disabled={!on && full}
                    onClick={() => togglePin(href)}
                    title={on ? t("nav.unpin") : full ? t("nav.pinFull", { max: MAX_PINS }) : t("nav.pin")}
                    aria-label={`${on ? t("nav.unpin") : t("nav.pin")} — ${label}`}
                    className={`absolute end-2 top-2 z-10 grid size-7 place-items-center rounded-md ${
                      on
                        ? "bg-brand text-white"
                        : "text-muted hover:bg-gray-100 disabled:opacity-40 dark:hover:bg-gray-800"
                    }`}
                  >
                    <Pin className="size-4" aria-hidden />
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </>
  );
}
