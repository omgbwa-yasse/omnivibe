import type { Metadata } from "next";
import Link from "next/link";

import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { casesOf } from "@/lib/collections";
import { currentEntity } from "@/lib/entity";

import { CASE_TONE } from "../status";
import { CollectionTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("collections.tabs.cases") };
}

const FILTERS = ["open", "active", "promised", "disputed", "legal", "closed"] as const;

/** Module 126 — collection cases, largest overdue first. */
export default async function CasesPage({ searchParams }: { searchParams: Promise<{ status?: string }> }) {
  const sp = await searchParams;
  const status = FILTERS.includes(sp.status as (typeof FILTERS)[number]) ? (sp.status as string) : "open";
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list;
  try {
    list = await casesOf(entity.id, status);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("collections.title"), href: "/collections" }, { label: t("collections.tabs.cases") }]}
      />
      <CollectionTabs current="cases" />
      <div className="flex flex-col gap-4 p-4">
        <nav aria-label={t("collections.filter")} className="flex flex-wrap gap-2">
          {FILTERS.map((f) => (
            <Link
              key={f}
              href={`/collections/cases?status=${f}`}
              aria-current={status === f ? "page" : undefined}
              className={status === f ? "btn-primary h-8" : "btn-secondary h-8"}
            >
              {t(f === "open" ? "collections.allOpen" : `collections.status.${f}`)}
            </Link>
          ))}
        </nav>
        {list.data.length === 0 ? (
          <EmptyState title={t("collections.noCase")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("collections.tabs.cases")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("collections.customer")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("collections.overdue")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("collections.lateDays")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("collections.level")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("collections.statusLabel")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("collections.assignedTo")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {list.data.map((c) => (
                  <tr key={c.id} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      <Link href={`/collections/cases/${c.id}`} className="text-brand hover:underline">
                        {c.partner_name}
                      </Link>
                    </th>
                    <td className="p-2 text-right font-medium tabular-nums">{money(c.overdue)}</td>
                    <td className="p-2 text-right tabular-nums">{c.late_days}</td>
                    <td className="p-2">
                      {c.level > 0 ? t("collections.levelN", { level: c.level }) : "—"}
                      {c.suggest_legal && c.status !== "legal" && (
                        <span className="ml-2">
                          <Badge tone="danger">{t("collections.legalSuggested")}</Badge>
                        </span>
                      )}
                    </td>
                    <td className="p-2">
                      <Badge tone={CASE_TONE[c.status]}>{t(`collections.status.${c.status}`)}</Badge>
                    </td>
                    <td className="p-2">{c.assigned_to || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
