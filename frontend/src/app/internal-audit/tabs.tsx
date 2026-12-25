import Link from "next/link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "audits", href: "/internal-audit" },
  { key: "followUp", href: "/internal-audit/follow-up" },
  { key: "plan", href: "/internal-audit/plan" },
  { key: "risks", href: "/internal-audit/risks" },
  { key: "committee", href: "/internal-audit/committee" },
  { key: "settings", href: "/internal-audit/settings" },
] as const;

type Key = (typeof TABS)[number]["key"];

/** Sub-navigation of module 118: the plan for auditors and readers of reports, reference data for managers. */
export async function AuditTabs({
  current,
  plan = false,
  manage = false,
}: {
  current: Key;
  plan?: boolean;
  manage?: boolean;
}) {
  const { t } = await getT();
  const tabs = TABS.filter(
    (tab) =>
      tab.key === current ||
      !["plan", "committee", "settings"].includes(tab.key) ||
      ((tab.key === "plan" || tab.key === "committee") && plan) ||
      (tab.key === "settings" && manage),
  );
  return (
    <nav aria-label={t("internalAudit.title")} className="flex gap-1 overflow-x-auto border-b border-line px-4">
      {tabs.map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium whitespace-nowrap ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`internalAudit.tabs.${tab.key}`)}
        </Link>
      ))}
    </nav>
  );
}
