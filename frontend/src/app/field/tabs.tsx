import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "planning", href: "/field" },
  { key: "list", href: "/field/list" },
  { key: "my", href: "/field/my" },
  { key: "sites", href: "/field/sites" },
  { key: "technicians", href: "/field/technicians" },
] as const;

/** Sub-navigation of module 77. */
export async function FieldTabs({ current }: { current: (typeof TABS)[number]["key"] }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("field.title")} className="flex gap-1 overflow-x-auto border-b border-line px-4">
      {TABS.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium whitespace-nowrap ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`field.tabs.${tab.key}`)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="field_service_contracts" href="/apps/field_service_contracts" label="Contrats de service" />
      </span>
    </nav>
  );
}
