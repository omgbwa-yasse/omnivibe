import Link from "next/link";

import { AddonLink } from "@/components/addon-link";

import { getT } from "@/i18n/server";

const TABS = [
  ["/training", "training.tabs.me", "all"],
  ["/training/catalog", "training.tabs.catalog", "all"],
  ["/training/sessions", "training.tabs.sessions", "manage"],
  ["/training/plan", "training.tabs.plan", "assess"],
  ["/training/skills", "training.tabs.skills", "assess"],
  ["/training/qualifications", "training.tabs.qualifications", "assess"],
  ["/training/reports", "training.tabs.reports", "report"],
  ["/training/config", "training.tabs.config", "reference"],
] as const;

type Rights = { manage?: boolean; assess?: boolean; report?: boolean; reference?: boolean; admin?: boolean };

/** Second-level navigation of module 129 (docs/03 § 3.11); tabs follow the rights given by the API. */
export async function TrainingTabs({ current, rights }: { current: string; rights?: Rights }) {
  const { t } = await getT();
  const r = rights ?? {};
  const show = (need: string) =>
    need === "all" ||
    r.manage ||
    (need === "assess" && r.assess) ||
    (need === "report" && r.report) ||
    (need === "reference" && (r.reference || r.admin));
  return (
    <nav aria-label={t("training.title")} className="flex flex-wrap gap-1 px-4 pt-4">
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
        <AddonLink addon="training_elearning" href="/apps/training_elearning" label="Formations en ligne" />
        <AddonLink addon="training_fund" href="/apps/training_fund" label="Financements" />
        <AddonLink addon="training_reviews" href="/apps/training_reviews" label="Évaluations à froid" />
      </span>
    </nav>
  );
}
