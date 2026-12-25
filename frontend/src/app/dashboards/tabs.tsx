import Link from "next/link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "boards", href: "/dashboards?list=1" },
  { key: "alerts", href: "/dashboards/alerts" },
] as const;

/** Sub-navigation of module 37. */
export async function DashboardTabs({ current }: { current: (typeof TABS)[number]["key"] | null }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("dashboards.title")} className="flex gap-1 border-b border-line px-4">
      {TABS.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`dashboards.tabs.${tab.key}`)}
        </Link>
      ))}
    </nav>
  );
}
