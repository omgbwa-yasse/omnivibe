import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "work-orders", href: "/maintenance" },
  { key: "requests", href: "/maintenance/requests" },
  { key: "equipment", href: "/maintenance/equipment" },
  { key: "settings", href: "/maintenance/settings" },
] as const;

/** Sub-navigation of module 35 (declarative nodes: module → tab). */
export async function MaintenanceTabs({ current }: { current: (typeof TABS)[number]["key"] }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("maintenance.title")} className="flex gap-1 border-b border-line px-4">
      {TABS.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`maintenance.tabs.${tab.key}`)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="maintenance_iot" href="/apps/maintenance_iot" label="Capteurs" />
        <AddonLink addon="maintenance_contractors" href="/apps/maintenance_contractors" label="Sous-traitants" />
      </span>
    </nav>
  );
}
