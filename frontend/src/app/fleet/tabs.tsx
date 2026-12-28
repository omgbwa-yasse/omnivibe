import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "deliveries", href: "/fleet" },
  { key: "rounds", href: "/fleet/rounds" },
  { key: "my", href: "/fleet/my" },
  { key: "vehicles", href: "/fleet/vehicles" },
  { key: "positions", href: "/fleet/positions" },
  { key: "billing", href: "/fleet/billing" },
  { key: "settings", href: "/fleet/settings" },
] as const;

type Key = (typeof TABS)[number]["key"];
type Rights = Partial<Record<"view" | "drive" | "dispatch" | "manage" | "report" | "admin", boolean>>;

/** Sub-navigation of module 36: drivers see their round, staff the rest. */
export async function FleetTabs({ current, rights }: { current: Key; rights: Rights }) {
  const { t } = await getT();
  const staff = !!(rights.view || rights.dispatch || rights.manage || rights.admin || rights.report);
  const show: Record<Key, boolean> = {
    deliveries: staff,
    rounds: staff,
    my: !!rights.drive,
    vehicles: staff,
    positions: staff,
    billing: !!(rights.dispatch || rights.manage || rights.admin),
    settings: !!(rights.manage || rights.report || rights.admin),
  };
  return (
    <nav aria-label={t("fleet.title")} className="flex gap-1 overflow-x-auto border-b border-line px-4">
      {TABS.filter((tab) => tab.key === current || show[tab.key]).map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium whitespace-nowrap ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`fleet.tabs.${tab.key}`)}
        </Link>
      ))}
      <span className="ms-auto flex flex-wrap gap-1">
        <AddonLink addon="fleet_optimizer" href="/apps/fleet_optimizer" label="Optimisation des tournées" />
      </span>
    </nav>
  );
}
