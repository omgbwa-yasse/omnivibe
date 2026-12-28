import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["/shifts", "shifts.tabs.me"],
  ["/shifts/planning", "shifts.tabs.planning"],
  ["/shifts/approvals", "shifts.tabs.approvals"],
  ["/shifts/reports", "shifts.tabs.reports"],
  ["/shifts/config", "shifts.tabs.config"],
] as const;

/** Second-level navigation of module 78 (§3.11). */
export async function ShiftsTabs({ current }: { current: string }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("shifts.title")} className="flex flex-wrap gap-1 px-4 pt-4">
      {TABS.map(([href, key]) => (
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
        <AddonLink addon="shifts_auto" href="/apps/shifts_auto" label="Planification automatique" />
        <AddonLink addon="shifts_marketplace" href="/apps/shifts_marketplace" label="Bourse aux créneaux" />
      </span>
    </nav>
  );
}
