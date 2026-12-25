import Link from "next/link";
import { Bell, Search } from "lucide-react";

import { AccountMenu } from "@/components/account-menu";
import { AiDock } from "@/components/ai-dock";
import { EntitySwitcher } from "@/components/entity-switcher";
import { NavLinks } from "@/components/nav-links";
import { BrandIcon, ModuleBarColor } from "@/components/module-bar-color";
import { SearchBox } from "@/components/search-box";
import { FileViewer } from "@/components/file-viewer";
import { getT } from "@/i18n/server";
import { MODULE_HREF } from "@/lib/module-routes";
import { modulesFor, request, unreadNotifications, type Me } from "@/lib/api";

import { currentEntity, listEntities } from "@/lib/entity";

/** App shell top bar, 48 px (design.md §7). */
export async function TopBar() {
  const { t, locale } = await getT();
  // The profile is read on its own: a 403 elsewhere (e.g. 2FA required) must not hide the user or the banner.
  const me = await request<Me>("GET", "/auth/me").catch(() => null);
  const [entities, current] = await Promise.all([listEntities(), currentEntity()]).catch(() => [[], null] as const);
  const unread = me ? await unreadNotifications().catch(() => 0) : 0;
  const modules = me && current ? await modulesFor(current.id).catch(() => []) : [];
  const off = new Set(modules.filter((m) => m.enabled === false).map((m) => m.name));
  const hidden = Object.entries(MODULE_HREF)
    .filter(([m]) => off.has(m))
    .map(([, href]) => href);
  const bellLabel = unread
    ? `${t("nav.notifications")} (${t("notifications.unreadCount", { count: unread })})`
    : t("nav.notifications");

  return (
    <>
      {/* Add-on « viewer »: file links open in the integrated viewer when it is installed. */}
      <FileViewer enabled={modules.some((m) => m.name === "viewer" && m.enabled !== false)} />
      <ModuleBarColor />
      <header className="topbar sticky top-0 z-[1030] flex h-[46px] items-center gap-3 px-4">
        <Link
          href="/"
          className="flex shrink-0 items-center gap-2 text-[1.1rem] font-semibold"
          aria-label={`Omni — ${t("nav.home")}`}
        >
          <BrandIcon />
          <span>Omni</span>
        </Link>

        <NavLinks hidden={hidden} />

        <div className="ms-auto flex shrink-0 items-center gap-1">
          {me && <SearchBox />}
          {me && (
            <Link href="/search" className="btn-secondary border-0 px-2 md:hidden" aria-label={t("search.title")}>
              <Search className="size-4" aria-hidden />
            </Link>
          )}
          <EntitySwitcher entities={[...entities]} currentId={current?.id ?? null} />
          <Link href="/notifications" className="btn-secondary relative border-0 px-2" aria-label={bellLabel}>
            <Bell className="size-4" aria-hidden />
            {unread > 0 && (
              <span
                aria-hidden
                className="absolute -end-0.5 -top-0.5 min-w-4 rounded-full bg-danger px-1 text-center text-[10px] leading-4 text-white"
              >
                {unread > 99 ? "99+" : unread}
              </span>
            )}
          </Link>
          {me && <AccountMenu name={me.name} />}
          {me && current && modules.some((m) => m.name === "ai_assistant" && m.enabled !== false) && (
            <AiDock entityId={current.id} lang={locale === "en" ? "en" : "fr"} />
          )}
        </div>
      </header>
      {me?.two_factor_setup_required && (
        <div role="alert" className="border-b border-line bg-warning-subtle px-4 py-2 text-sm">
          {t("security.requiredBanner")}{" "}
          <Link href="/account/security" className="font-medium text-brand underline">
            {t("security.setupNow")}
          </Link>
        </div>
      )}
    </>
  );
}
