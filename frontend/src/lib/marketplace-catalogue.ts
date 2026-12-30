import { ADDON_NAMES } from "@/lib/addon-names";
import { APPS, APP_GROUPS } from "@/lib/apps-catalog";
import { MODULE_HREF } from "@/lib/module-routes";

/** One row of GET /marketplace. */
export type CatalogueRow = {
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
  associations: ["Associations", "Associations"],
};

/** Interface name of a manifest category (its key when it has none). */
export const categoryName = (key: string, en: boolean): string => CATEGORY[key]?.[en ? 1 : 0] ?? key;

/** Hidden from the shop: managed inside « Intelligence artificielle » (module 8). */
export const HIDDEN_APPS = new Set(["ai_shell", "ai_gateway"]);

// Navigation key of the apps that have their own screens, when it is not the name of the module.
const NAV_KEY: Record<string, string> = {
  correspondence: "mail",
  tax_engine: "taxes",
  field_service: "field",
  internal_audit: "internalAudit",
  ai_assistant: "assistant",
  fixed_assets: "fixedAssets",
};

/** Interface name of an app: the one of the navigation, else of the catalogue (manifests carry an English label). */
export function labelOf(row: Pick<CatalogueRow, "name" | "label">, en: boolean, t: (key: string) => string): string {
  if (MODULE_HREF[row.name]) {
    const key = `nav.${NAV_KEY[row.name] ?? row.name}`;
    const text = t(key);
    if (text && text !== key) return text;
  }
  const app = APPS.find((a) => a.module === row.name);
  if (app) return en ? app.en : app.fr;
  const named = ADDON_NAMES[row.name];
  return named ? named[en ? 1 : 0] : row.label;
}

export function categoryOf(
  row: Pick<CatalogueRow, "name" | "kind" | "category" | "requires">,
  rows: CatalogueRow[],
  en: boolean,
): { key: string; label: string } {
  // An add-on without a category takes the one of the app it extends (its first requirement).
  if (!row.category && row.kind === "addon") {
    const parent = rows.find((x) => x.name === row.requires[0]);
    if (parent && parent.name !== row.name) return categoryOf(parent, rows, en);
  }
  const app = APPS.find((a) => a.module === row.name);
  const key = app?.group ?? (row.category || "other");
  const group = APP_GROUPS.find((g) => g.id === key); // one name per key (e.g. finance)
  if (group) return { key: group.id, label: en ? group.en : group.fr };
  const named = CATEGORY[key];
  return { key, label: named ? named[en ? 1 : 0] : en ? "Other" : "Autres" };
}

export type Kind = "all" | "module" | "addon" | "pack";
export const kindOf = (k: string): Exclude<Kind, "all"> =>
  k === "addon" ? "addon" : k.endsWith("_pack") ? "pack" : "module";
