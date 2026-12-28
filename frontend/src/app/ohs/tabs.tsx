import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";
import type { Rights } from "@/lib/ohs";

const TABS = [
  ["/ohs", "ohs.tabs.home", "all"],
  ["/ohs/incidents", "ohs.tabs.incidents", "view"],
  ["/ohs/risks", "ohs.tabs.risks", "view"],
  ["/ohs/actions", "ohs.tabs.actions", "view"],
  ["/ohs/ppe", "ohs.tabs.ppe", "view"],
  ["/ohs/inspections", "ohs.tabs.inspections", "view"],
  ["/ohs/permits", "ohs.tabs.permits", "view"],
  ["/ohs/config", "ohs.tabs.config", "config"],
] as const;

/** Second-level navigation of module 128; tabs follow the rights given by the API. */
export async function OhsTabs({ current, rights }: { current: string; rights: Rights }) {
  const { t } = await getT();
  const show = (need: string) =>
    need === "all" ||
    (need === "view" && rights.view) ||
    (need === "config" && (rights.reference || rights.admin || rights.manage));
  return (
    <nav aria-label={t("ohs.title")} className="flex flex-wrap gap-1 px-4 pt-4">
      {TABS.filter(([, , need]) => show(need)).map(([href, key]) => (
        <Link
          key={href}
          href={href}
          aria-current={current === href ? "page" : undefined}
          className={`rounded-md px-3 py-1 text-sm font-medium ${current === href ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`}
        >
          {t(key)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="ohs_medical" href="/apps/ohs_medical" label="Visites médicales" />
        <AddonLink addon="ohs_chemicals" href="/apps/ohs_chemicals" label="Produits chimiques" />
        <AddonLink addon="ohs_lockout" href="/apps/ohs_lockout" label="Consignations" />
      </span>
    </nav>
  );
}
