import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["/attendance", "attendance.tabs.me"],
  ["/attendance/sheet", "attendance.tabs.sheet"],
  ["/attendance/approvals", "attendance.tabs.approvals"],
  ["/attendance/team", "attendance.tabs.team"],
  ["/attendance/periods", "attendance.tabs.periods"],
  ["/attendance/reports", "attendance.tabs.reports"],
  ["/attendance/config", "attendance.tabs.config"],
] as const;

/** Second-level navigation of module 33 (§3.11). */
export async function AttendanceTabs({ current }: { current: string }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("attendance.title")} className="flex flex-wrap gap-1 px-4 pt-4">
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
        <AddonLink addon="attendance_geofence" href="/apps/attendance_geofence" label="Zones de pointage" />
        <AddonLink addon="attendance_workflow" href="/apps/attendance_workflow" label="Validation de direction" />
      </span>
    </nav>
  );
}
