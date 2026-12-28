"use client";

import { useRef, useSyncExternalStore } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  CalendarClock,
  Blocks,
  Building2,
  CircleUser,
  CreditCard,
  IdCard,
  Languages,
  LogOut,
  PanelLeft,
  Palette,
  Settings,
  ShieldCheck,
} from "lucide-react";

import { logout, setLocale, setTheme } from "@/app/auth-actions";
import { THEMES } from "@/lib/theme";
import { currentNavMode, onNavMode, toggleNavMode } from "@/lib/nav-mode";
import { LOCALES } from "@/i18n";
import { useT } from "@/i18n/client";

const LANGUAGE_NAMES = { fr: "Français", en: "English" } as const;

/** Account menu: user name, interface language, sign out. Native <details>: keyboard and no-JS friendly. */
export function AccountMenu({ name }: { name: string }) {
  const { t, locale } = useT();
  const menu = useRef<HTMLDetailsElement>(null);
  // Inside a module, the statistics open on that module.
  const mod = /^\/apps\/([^/?]+)/.exec(usePathname() ?? "")?.[1];
  const close = () => {
    if (menu.current) menu.current.open = false;
  };
  const side = useSyncExternalStore(
    onNavMode,
    () => currentNavMode() === "side",
    () => false,
  );
  return (
    <details ref={menu} className="relative">
      <summary
        className="btn-secondary cursor-pointer list-none border-0 px-2 [&::-webkit-details-marker]:hidden"
        aria-label={t("nav.account")}
      >
        <CircleUser className="size-5" aria-hidden />
        <span className="hidden max-w-32 truncate lg:inline">{name}</span>
      </summary>
      <div className="absolute end-0 top-10 z-[1000] w-56 rounded-lg border border-line bg-surface p-2 shadow-md">
        <p className="truncate px-2 py-1 text-sm font-medium">{name}</p>
        <Link
          href="/me"
          onClick={close}
          className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          <IdCard className="size-4" aria-hidden /> Mon espace
        </Link>
        <Link
          href="/member/association"
          onClick={close}
          className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          <IdCard className="size-4" aria-hidden /> {t("nav.myAssociation")}
        </Link>
        <nav className="border-t border-line py-1 md:hidden" aria-label={t("nav.account")}>
          {[
            { href: "/entities", label: t("nav.entities"), icon: Building2 },
            { href: "/modules", label: t("nav.modules"), icon: Blocks },
            { href: "/account/security", label: t("security.title"), icon: ShieldCheck },
            { href: "/billing", label: t("billing.title"), icon: CreditCard },
          ].map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              onClick={close}
              className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
            >
              <Icon className="size-4" aria-hidden /> {label}
            </Link>
          ))}
        </nav>
        <form action={setTheme} onSubmit={close} className="border-t border-line px-2 py-2">
          <p className="mb-1 flex items-center gap-1.5 text-xs text-muted">
            <Palette className="size-3.5" aria-hidden /> {locale === "en" ? "Colour" : "Couleur"}
          </p>
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(THEMES).map(([key, th]) => (
              <button
                key={key}
                type="submit"
                name="theme"
                value={key}
                title={locale === "en" ? th.en : th.fr}
                aria-label={locale === "en" ? th.en : th.fr}
                className="size-6 rounded-full ring-1 ring-black/10 hover:ring-2 hover:ring-black/30"
                style={{ background: th.bg }}
              />
            ))}
          </div>
        </form>
        <Link
          href={mod ? `/statistics?module=${mod}` : "/statistics"}
          onClick={close}
          className="flex items-center gap-2 rounded-md border-t border-line px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          <BarChart3 className="size-4" aria-hidden /> {t("nav.statistics")}
        </Link>
        <Link
          href={mod ? `/settings/${mod}` : "/settings"}
          onClick={close}
          className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          <Settings className="size-4" aria-hidden /> {locale === "en" ? "Settings" : "Paramètres"}
        </Link>
        <button
          type="button"
          role="switch"
          aria-checked={side}
          onClick={toggleNavMode}
          title="Alt+M"
          className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          <PanelLeft className="size-4" aria-hidden /> {locale === "en" ? "Side menu" : "Menu latéral"}
          <span
            aria-hidden
            className={`ms-auto inline-flex h-4 w-7 items-center rounded-full p-0.5 ${side ? "bg-brand" : "bg-gray-300 dark:bg-gray-600"}`}
          >
            <span
              className={`size-3 rounded-full bg-white transition-transform ${side ? "translate-x-3 rtl:-translate-x-3" : ""}`}
            />
          </span>
        </button>
        <Link
          href="/activities"
          onClick={close}
          className="flex items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
        >
          <CalendarClock className="size-4" aria-hidden /> {locale === "en" ? "My activities" : "Mes activités"}
        </Link>
        <form action={setLocale} onSubmit={close} className="border-t border-line px-2 py-2">
          <p className="mb-1 flex items-center gap-1.5 text-xs text-muted">
            <Languages className="size-3.5" aria-hidden /> {t("nav.language")}
          </p>
          <div className="flex gap-1">
            {LOCALES.map((l) => (
              <button
                key={l}
                type="submit"
                name="locale"
                value={l}
                aria-pressed={l === locale}
                className={`flex-1 rounded-md px-2 py-1 text-sm ${l === locale ? "bg-brand-subtle font-medium text-brand" : "hover:bg-gray-100 dark:hover:bg-gray-800"}`}
              >
                {LANGUAGE_NAMES[l]}
              </button>
            ))}
          </div>
        </form>
        <form action={logout} className="border-t border-line pt-2">
          <button
            type="submit"
            className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            <LogOut className="size-4" aria-hidden /> {t("nav.logout")}
          </button>
        </form>
      </div>
    </details>
  );
}
