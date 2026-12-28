import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["report", "/analytic", "analytic.tabs.report"],
  ["lines", "/analytic/lines", "analytic.tabs.lines"],
  ["settings", "/analytic/settings", "analytic.tabs.settings"],
] as const;

/** Second-level navigation of module 119. */
export async function AnalyticTabs({ current }: { current: (typeof TABS)[number][0] }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("analytic.title")} className="flex flex-wrap gap-1 px-4 pt-4">
      {TABS.map(([key, href, label]) => (
        <Link
          key={key}
          href={href}
          aria-current={current === key ? "page" : undefined}
          className={`rounded-md px-3 py-1 text-sm font-medium ${current === key ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
        >
          {t(label)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="analytic_allocation_keys" href="/apps/analytic_allocation_keys" label="Clés de répartition" />
      </span>
    </nav>
  );
}
