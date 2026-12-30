import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { APPS } from "@/lib/apps-catalog";
import { NoEntity, currentEntity } from "@/lib/entity";
import { HIDDEN_APPS, categoryOf, labelOf, type CatalogueRow, type Kind } from "@/lib/marketplace-catalogue";
import { MODULE_HREF } from "@/lib/module-routes";

import { Shop, type ShopApp } from "./shop";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("nav.marketplace") };
}

const KINDS: Kind[] = ["all", "module", "addon", "pack"];

/** Marketplace: every application, installed or not, like a shop (alphabetical, by category).
 *  `?category=` and `?type=` open it on a filter (links of the detail pages). */
export default async function MarketplacePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { t, locale } = await getT();
  const en = locale.startsWith("en");
  const query = await searchParams;
  let rows: CatalogueRow[];
  let canManage = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const data = await request<{ data: CatalogueRow[]; can_manage: boolean }>(
      "GET",
      `/marketplace?entity=${entity.id}`,
    );
    rows = data.data;
    canManage = data.can_manage;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("modules.title") : error} />;
  }

  const apps: ShopApp[] = rows
    .filter((r) => !HIDDEN_APPS.has(r.name))
    .map((r) => {
      const c = categoryOf(r, rows, en);
      return {
        name: r.name,
        label: labelOf(r, en, t),
        number: r.number,
        kind: r.kind,
        version: r.version,
        description: r.description,
        installed: r.installed,
        category: c.key,
        categoryLabel: c.label,
        href: MODULE_HREF[r.name] ?? (APPS.some((a) => a.module === r.name) ? `/apps/${r.name}` : null),
        requires: r.requires.map((n) => labelOf(rows.find((x) => x.name === n) ?? { name: n, label: n }, en, t)),
      };
    })
    .sort((a, b) => a.label.localeCompare(b.label, en ? "en" : "fr"));

  const category = apps.some((a) => a.category === query.category) ? String(query.category) : "";
  const kind = KINDS.find((k) => k === query.type) ?? "module";
  return (
    <>
      <ControlPanel crumbs={[{ label: t("nav.marketplace") }]} />
      <Shop
        key={`${kind}:${category}`}
        apps={apps}
        canManage={canManage}
        en={en}
        initialCategory={category}
        initialKind={kind}
      />
    </>
  );
}
