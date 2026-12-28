import type { Metadata } from "next";
import { ADDON_NAMES } from "@/lib/addon-names";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { request } from "@/lib/api";
import { APPS, APP_GROUPS } from "@/lib/apps-catalog";
import { NoEntity, currentEntity } from "@/lib/entity";
import { MODULE_HREF } from "@/lib/module-routes";

import { Shop, type ShopApp } from "./shop";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("nav.marketplace") };
}

type Row = {
  name: string;
  number: number | null;
  label: string;
  kind: string;
  category: string;
  version: string;
  description: string;
  installed: boolean;
  requires: string[];
};

// Names of the manifest categories (sector apps take their /apps group instead).
const CATEGORY: Record<string, [string, string]> = {
  core: ["Outils communs", "Shared tools"],
  collaboration: ["Collaboration", "Collaboration"],
  commercial: ["Commercial et clients", "Sales and customers"],
  finance: ["Finance", "Finance"],
  operations: ["Opérations", "Operations"],
  hr: ["Ressources humaines", "Human resources"],
  governance: ["Gouvernance et conformité", "Governance and compliance"],
  health: ["Santé", "Health"],
  education: ["Éducation", "Education"],
  culture: ["Culture", "Culture"],
  agriculture: ["Agriculture, pêche et mines", "Agriculture, fishing and mining"],
  commerce: ["Commerce et restauration", "Retail and food"],
  services: ["Hébergement, loisirs et services", "Hospitality, leisure and services"],
  real_estate: ["Immobilier et construction", "Real estate and construction"],
  transport: ["Transport et logistique", "Transport and logistics"],
};

// French and English names of the add-ons (their manifests carry an English label only).

// Hidden from the shop: managed inside « Intelligence artificielle » (module 8).
const HIDDEN = new Set(["ai_shell", "ai_gateway"]);

/** Marketplace: every application, installed or not, like a shop (alphabetical, by category). */
export default async function MarketplacePage() {
  const { t, locale } = await getT();
  const en = locale.startsWith("en");
  let rows: Row[];
  let canManage = false;
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    const data = await request<{ data: Row[]; can_manage: boolean }>("GET", `/marketplace?entity=${entity.id}`);
    rows = data.data;
    canManage = data.can_manage;
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("modules.title") : error} />;
  }

  const labelOf = (r: Row) => {
    const app = APPS.find((a) => a.module === r.name);
    if (app) return en ? app.en : app.fr;
    const named = ADDON_NAMES[r.name];
    return named ? named[en ? 1 : 0] : r.label;
  };
  const categoryOf = (r: Row): { key: string; label: string } => {
    // An add-on without a category takes the one of the app it extends (its first requirement).
    if (!r.category && r.kind === "addon") {
      const parent = rows.find((x) => x.name === r.requires[0]);
      if (parent && parent.name !== r.name) return categoryOf(parent);
    }
    const app = APPS.find((a) => a.module === r.name);
    const group = app && APP_GROUPS.find((g) => g.id === app.group);
    if (group) return { key: group.id, label: en ? group.en : group.fr };
    const key = r.category || "other";
    const same = APP_GROUPS.find((g) => g.id === key); // one name per key (e.g. finance)
    if (same) return { key, label: en ? same.en : same.fr };
    const named = CATEGORY[key];
    return { key, label: named ? named[en ? 1 : 0] : en ? "Other" : "Autres" };
  };
  const apps: ShopApp[] = rows
    .filter((r) => !HIDDEN.has(r.name))
    .map((r) => {
      const c = categoryOf(r);
      return {
        name: r.name,
        label: labelOf(r),
        number: r.number,
        kind: r.kind,
        version: r.version,
        description: r.description,
        installed: r.installed,
        category: c.key,
        categoryLabel: c.label,
        href: MODULE_HREF[r.name] ?? (APPS.some((a) => a.module === r.name) ? `/apps/${r.name}` : null),
        requires: r.requires.map((n) => labelOf(rows.find((x) => x.name === n) ?? { ...r, name: n, label: n })),
      };
    })
    .sort((a, b) => a.label.localeCompare(b.label, en ? "en" : "fr"));

  return (
    <>
      <ControlPanel crumbs={[{ label: t("nav.marketplace") }]} />
      <Shop apps={apps} canManage={canManage} en={en} />
    </>
  );
}
