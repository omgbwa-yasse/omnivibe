import type { Metadata } from "next";
import Link from "next/link";

import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { BUCKETS, receivablesOf } from "@/lib/collections";
import { currentEntity } from "@/lib/entity";

import { runDunning } from "./actions";
import { CASE_TONE } from "./status";
import { CollectionTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("collections.title") };
}

/** Module 126 — R01 aged balance by customer and R02 DSO. */
export default async function CollectionsPage() {
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let r;
  try {
    r = await receivablesOf(entity.id);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string | number) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );

  return (
    <>
      <ControlPanel crumbs={[{ label: t("collections.title") }]}>
        {r.can.includes("collections.admin") && (
          <SubmitForm action={runDunning} label={t("collections.run")} confirm={false}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <p className="text-sm text-muted">{t("collections.runHint")}</p>
          </SubmitForm>
        )}
      </ControlPanel>
      <CollectionTabs current="balance" badge={r.to_send} />
      <div className="flex flex-col gap-4 p-4">
        {r.to_send > 0 && (
          <Link href="/collections/reminders" className="card flex items-center gap-2 p-3 text-sm hover:bg-subtle">
            <Badge tone="warning">{r.to_send}</Badge> {t("collections.toSendBanner")}
          </Link>
        )}
        {r.rows.length === 0 ? (
          <EmptyState title={t("collections.noReceivable")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("collections.agedCaption")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("collections.customer")}
                  </th>
                  {BUCKETS.map((b) => (
                    <th key={b} scope="col" className="p-2 text-right">
                      {t(`collections.bucket.${b}`)}
                    </th>
                  ))}
                  <th scope="col" className="p-2 text-right">
                    {t("collections.balance")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("collections.case")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {r.rows.map((row) => (
                  <tr key={row.partner_ref} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      {row.partner_name}
                      <div className="font-mono text-xs text-muted">{row.partner_ref}</div>
                    </th>
                    {BUCKETS.map((b) => (
                      <td
                        key={b}
                        className={`p-2 text-right tabular-nums ${Number(row[b]) === 0 ? "text-muted" : b === "d90_plus" ? "font-medium text-danger-text" : ""}`}
                      >
                        {Number(row[b]) === 0 ? "·" : money(row[b])}
                      </td>
                    ))}
                    <td className="p-2 text-right font-medium tabular-nums">{money(row.balance)}</td>
                    <td className="p-2">
                      {row.case_id ? (
                        <Link href={`/collections/cases/${row.case_id}`}>
                          <Badge tone={CASE_TONE[row.case_status]}>{t(`collections.status.${row.case_status}`)}</Badge>
                        </Link>
                      ) : (
                        <span className="text-muted">—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="font-medium">
                  <th scope="row" className="p-2 text-left">
                    {t("collections.total")}
                  </th>
                  {BUCKETS.map((b) => (
                    <td key={b} className="p-2 text-right tabular-nums">
                      {money(r.totals[b])}
                    </td>
                  ))}
                  <td className="p-2 text-right tabular-nums">{money(r.receivable)}</td>
                  <td />
                </tr>
              </tfoot>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
