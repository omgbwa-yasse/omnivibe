import type { MenuItem } from "./module-menus";

/**
 * What the administrator does with associations: their structure, the portal accounts, the profiles and the rights.
 * Everything else (members, dues, meetings, activities…) is managed in the portal by the members who hold the
 * rights: /association/<slug>/manage. Accounts, profiles and rights open inside one association
 * (/association/<slug>/portal/…), chosen on /apps/associations/access. Shared by the menu (client) and the generic screens (server).
 */
export const ASSOCIATIONS_HOME = "/apps/associations";

export const isAssociationApp = (module: string) => /^associations(_|$)/.test(module);

/** Same array on every render: the menu components compare it by reference. */
export const ASSOCIATION_ADMIN_MENU: MenuItem[] = [
  { href: "/apps/associations/associations", fr: "Associations", en: "Associations", slug: "members" },
  {
    href: "/apps/associations/sections",
    fr: "Sections et antennes",
    en: "Sections and branches",
    slug: "branches",
    short: "Sections",
  },
  {
    href: "/apps/associations/access",
    fr: "Comptes, profils et droits",
    en: "Accounts, profiles and rights",
    slug: "rules",
    short: "Accès",
  },
  { href: "/apps/associations/addons", fr: "Add-ons", en: "Add-ons", slug: "addons", icon: "settings" },
  { href: "/apps/associations/types", fr: "Configuration", en: "Configuration", slug: "settings", icon: "settings" },
];

const ADMIN_RESOURCES = new Set([
  "associations",
  "sections",
  "organs",
  "mandates",
  "statutes",
  "filings",
  "types",
  "categories",
  "offices",
  "aid-kinds",
]);

/** False for the daily records of the associations module: they are managed in the portal. */
export const isAssociationAdminResource = (module: string, resource: string) =>
  module !== "associations" || ADMIN_RESOURCES.has(resource);
