import Link from "next/link";


import { getT } from "@/i18n/server";
import type { Rights } from "@/lib/recruitment";

const TABS = [
  ["/recruitment", "recruitment.tabs.home", "all"],
  ["/recruitment/requisitions", "recruitment.tabs.requisitions", "request"],
  ["/recruitment/openings", "recruitment.tabs.openings", "all"],
  ["/recruitment/candidates", "recruitment.tabs.candidates", "manage"],
  ["/recruitment/reports", "recruitment.tabs.reports", "report"],
  ["/recruitment/config", "recruitment.tabs.config", "reference"],
] as const;

/** Second-level navigation of module 34 (docs/03 § 3.11); tabs follow the rights given by the API. */
export async function RecruitmentTabs({ current, rights }: { current: string; rights?: Partial<Rights> }) {
  const { t } = await getT();
  const r = rights ?? {};
  const show = (need: string) =>
    need === "all" ||
    r.manage ||
    (need === "request" && (r.request || r.approve_requisition)) ||
    (need === "report" && r.report) ||
    (need === "reference" && (r.reference || r.admin));
  return (
    <nav aria-label={t("recruitment.title")} className="flex flex-wrap gap-1 px-4 pt-4">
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
    </nav>
  );
}
