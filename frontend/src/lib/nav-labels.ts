/**
 * i18n key of the name of each app that has its own screens (same names as the top bar), usable on the server.
 * Keep in step with LINKS in components/nav-links.tsx.
 */
import { APPS } from "./apps-catalog";
import type { RightOrigin } from "./core";
import { MODULE_HREF } from "./module-routes";

export const NAV_LABEL: Record<string, string> = {
  "/apps": "nav.apps",
  "/mail": "nav.mail",
  "/tasks": "nav.tasks",
  "/maintenance": "nav.maintenance",
  "/helpdesk": "nav.helpdesk",
  "/dashboards": "nav.dashboards",
  "/statistics": "nav.statistics",
  "/quality": "nav.quality",
  "/field": "nav.field",
  "/legal": "nav.legal",
  "/internal-audit": "nav.internalAudit",
  "/privacy": "nav.privacy",
  "/fleet": "nav.fleet",
  "/hr": "nav.hr",
  "/attendance": "nav.attendance",
  "/shifts": "nav.shifts",
  "/payroll": "nav.payroll",
  "/training": "nav.training",
  "/recruitment": "nav.recruitment",
  "/ohs": "nav.ohs",
  "/projects": "nav.projects",
  "/calendar": "nav.calendar",
  "/contacts": "nav.contacts",
  "/archives": "nav.archives",
  "/products": "nav.products",
  "/assistant": "nav.assistant",
  "/studio": "nav.studio",
  "/accounting": "nav.accounting",
  "/taxes": "nav.taxes",
  "/treasury": "nav.treasury",
  "/analytic": "nav.analytic",
  "/budgets": "nav.budgets",
  "/fixed-assets": "nav.fixedAssets",
  "/payments": "nav.payments",
  "/collections": "nav.collections",
  "/organization": "nav.organization",
  "/users": "nav.users",
  "/audit": "nav.audit",
  "/entities": "nav.entities",
  "/modules": "nav.modules",
  "/settings": "nav.settings",
  "/": "nav.home",
};

/** Interface name of an app: the /apps catalogue, else the top-bar name, else `fallback` (the manifest's). */
export function appName(module: string, t: (key: string) => string, en: boolean, fallback = module): string {
  const cat = APPS.find((a) => a.module === module);
  if (cat) return en ? cat.en : cat.fr;
  const key = MODULE_HREF[module] && NAV_LABEL[MODULE_HREF[module]];
  return key ? t(key) : fallback;
}

/** « Stock · Gestionnaire », « Poste : Magasinier » or « Droit individuel » (module 2, F04/F05). */
export function originLabel(o: RightOrigin, t: (key: string) => string, en: boolean): string {
  if ("module" in o) return `${appName(o.module, t, en)} · ${o.profile}`;
  if ("position" in o) return `${en ? "Position" : "Poste"} : ${o.position}`;
  return en ? "Individual right" : "Droit individuel";
}
