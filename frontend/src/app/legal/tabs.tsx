import Link from "next/link";
import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "matters", href: "/legal" },
  { key: "agenda", href: "/legal/agenda" },
  { key: "settings", href: "/legal/settings" },
] as const;

/** Sub-navigation of module 117. */
export async function LegalTabs({
  current,
  manage = false,
}: {
  current: (typeof TABS)[number]["key"];
  manage?: boolean;
}) {
  const { t } = await getT();
  const tabs = TABS.filter((tab) => tab.key !== "settings" || manage || current === "settings");
  return (
    <nav aria-label={t("legal.title")} className="flex gap-1 overflow-x-auto border-b border-line px-4">
      {tabs.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium whitespace-nowrap ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`legal.tabs.${tab.key}`)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="legal_corporate" href="/apps/legal_corporate" label="Secrétariat juridique" />
        <AddonLink addon="legal_contracts" href="/apps/legal_contracts" label="Contrats en litige" />
        <AddonLink addon="legal_accounting" href="/apps/legal_accounting" label="Provisions comptables" />
      </span>
    </nav>
  );
}
