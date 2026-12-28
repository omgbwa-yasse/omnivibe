import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "tickets", href: "/helpdesk" },
  { key: "assets", href: "/helpdesk/assets" },
  { key: "licenses", href: "/helpdesk/licenses" },
  { key: "settings", href: "/helpdesk/settings" },
] as const;

/** Sub-navigation of module 134. */
export async function HelpdeskTabs({ current }: { current: (typeof TABS)[number]["key"] }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("helpdesk.title")} className="flex gap-1 border-b border-line px-4">
      {TABS.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`helpdesk.tabs.${tab.key}`)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="helpdesk_discovery" href="/apps/helpdesk_discovery" label="Découverte réseau" />
      </span>
    </nav>
  );
}
