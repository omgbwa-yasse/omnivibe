import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["/payroll", "payroll.tabs.me"],
  ["/payroll/period", "payroll.tabs.period"],
  ["/payroll/recalls", "payroll.tabs.recalls"],
  ["/payroll/reports", "payroll.tabs.reports"],
  ["/payroll/config", "payroll.tabs.config"],
] as const;

/** Second-level navigation of module 32 (§3.12). */
export async function PayrollTabs({ current }: { current: string }) {
  const { t } = await getT();
  return (
    <nav aria-label={t("payroll.title")} className="flex flex-wrap gap-1 px-4 pt-4">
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
        <AddonLink addon="payroll_loans" href="/apps/payroll_loans" label="Prêts et avances" />
      </span>
    </nav>
  );
}
