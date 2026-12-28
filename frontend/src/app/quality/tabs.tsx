import Link from "next/link";
import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "nc", href: "/quality" },
  { key: "actions", href: "/quality/actions" },
  { key: "processes", href: "/quality/processes" },
  { key: "reviews", href: "/quality/reviews" },
] as const;

/** Sub-navigation of module 38. */
export async function QualityTabs({ current }: { current: (typeof TABS)[number]["key"] }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("quality.title")} className="flex gap-1 overflow-x-auto border-b border-line px-4">
      {TABS.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium whitespace-nowrap ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`quality.tabs.${tab.key}`)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="quality_8d" href="/apps/quality_8d" label="8D" />
        <AddonLink addon="quality_suppliers" href="/apps/quality_suppliers" label="Qualité fournisseurs" />
        <AddonLink addon="quality_documents" href="/apps/quality_documents" label="Maîtrise documentaire" />
      </span>
    </nav>
  );
}
