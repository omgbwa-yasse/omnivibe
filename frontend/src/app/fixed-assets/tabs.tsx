import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["assets", "/fixed-assets", "fixedAssets.tabs.assets"],
  ["register", "/fixed-assets/register", "fixedAssets.tabs.register"],
  ["inventories", "/fixed-assets/inventories", "fixedAssets.tabs.inventories"],
  ["categories", "/fixed-assets/categories", "fixedAssets.tabs.categories"],
] as const;

/** Second-level navigation of module 30. */
export async function AssetTabs({ current }: { current: (typeof TABS)[number][0] }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("fixedAssets.title")} className="flex flex-wrap gap-1 px-4 pt-4">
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
        <AddonLink addon="fixed_assets_inventory_scan" href="/apps/fixed_assets_inventory_scan" label="Lectures de codes" />
      </span>
    </nav>
  );
}
