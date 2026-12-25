import Link from "next/link";

import { getT } from "@/i18n/server";

const TABS = [
  { key: "registry", href: "/privacy" },
  { key: "requests", href: "/privacy/requests" },
  { key: "breaches", href: "/privacy/breaches" },
  { key: "settings", href: "/privacy/settings" },
] as const;

type Key = (typeof TABS)[number]["key"];

/** Sub-navigation of module 125: requests for those who handle them, settings and reports for the DPO. */
export async function PrivacyTabs({
  current,
  handle = false,
  manage = false,
}: {
  current: Key;
  handle?: boolean;
  manage?: boolean;
}) {
  const { t } = await getT();
  const show = { registry: true, requests: handle, breaches: true, settings: manage };
  return (
    <nav aria-label={t("privacy.title")} className="flex gap-1 overflow-x-auto border-b border-line px-4">
      {TABS.filter((tab) => tab.key === current || show[tab.key]).map((tab) => (
        <Link
          key={tab.key}
          href={tab.href}
          aria-current={current === tab.key ? "page" : undefined}
          className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium whitespace-nowrap ${
            current === tab.key ? "border-brand text-brand" : "border-transparent text-muted hover:text-fg"
          }`}
        >
          {t(`privacy.tabs.${tab.key}`)}
        </Link>
      ))}
    </nav>
  );
}
