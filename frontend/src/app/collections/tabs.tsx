import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["balance", "/collections", "collections.tabs.balance"],
  ["cases", "/collections/cases", "collections.tabs.cases"],
  ["reminders", "/collections/reminders", "collections.tabs.reminders"],
  ["scenarios", "/collections/scenarios", "collections.tabs.scenarios"],
] as const;

/** Second-level navigation of module 126. */
export async function CollectionTabs({ current, badge }: { current: (typeof TABS)[number][0]; badge?: number }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("collections.title")} className="flex flex-wrap gap-1 px-4 pt-4">
      {TABS.map(([key, href, label]) => (
        <Link
          key={key}
          href={href}
          aria-current={current === key ? "page" : undefined}
          className={`rounded-md px-3 py-1 text-sm font-medium ${current === key ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
        >
          {t(label)}
          {key === "reminders" && badge ? (
            <span className="ml-1.5 rounded-full bg-warning-subtle px-1.5 text-xs text-warning-text">{badge}</span>
          ) : null}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="collections_legal" href="/apps/collections_legal" label="Contentieux" />
      </span>
    </nav>
  );
}
