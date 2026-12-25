import type { Metadata } from "next";
import Link from "next/link";

import { Field } from "@/components/form";
import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { assetRegister } from "@/lib/fixed-assets";

import { postDepreciation } from "../actions";
import { AssetTabs } from "../tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fixedAssets.tabs.register") };
}

/** Module 30 — R01 register by category and the depreciation of the year (posted / still to post). */
export default async function RegisterPage({ searchParams }: { searchParams: Promise<{ year?: string }> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  const year = Number(sp.year) || new Date().getFullYear();
  let reg;
  try {
    reg = await assetRegister(entity.id, year);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: number | string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const sum = (k: "gross" | "accumulated" | "book_value" | "posted" | "planned") =>
    reg.rows.reduce((s, r) => s + Number(r[k]), 0);
  const toPost = sum("planned");

  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("fixedAssets.title"), href: "/fixed-assets" }, { label: t("fixedAssets.tabs.register") }]}
      >
        <nav aria-label={t("fixedAssets.year")} className="flex gap-1">
          {[year - 1, year, year + 1].map((y) => (
            <Link
              key={y}
              href={`/fixed-assets/register?year=${y}`}
              aria-current={y === year ? "page" : undefined}
              className={y === year ? "btn-primary h-8" : "btn-secondary h-8"}
            >
              {y}
            </Link>
          ))}
        </nav>
        {reg.can.includes("fixed_assets.post_depreciation") && toPost > 0 && (
          <SubmitForm action={postDepreciation} label={t("fixedAssets.postDepreciation")}>
            <input type="hidden" name="entity_id" value={entity.id} />
            <p className="text-sm text-muted">{t("fixedAssets.postHint", { amount: money(toPost) })}</p>
            <Field name="until" type="date" label={t("fixedAssets.until")} required defaultValue={`${year}-12-31`} />
          </SubmitForm>
        )}
      </ControlPanel>
      <AssetTabs current="register" />
      <div className="flex flex-col gap-4 p-4">
        {reg.rows.length === 0 ? (
          <EmptyState title={t("fixedAssets.empty")} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("fixedAssets.registerCaption", { year })}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("fixedAssets.category")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.count")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.gross")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.accumulated")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.bookValue")}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.postedYear", { year })}
                  </th>
                  <th scope="col" className="p-2 text-right">
                    {t("fixedAssets.toPost")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {reg.rows.map((r) => (
                  <tr key={r.category} className="border-b border-line">
                    <th scope="row" className="p-2 text-left font-normal">
                      {r.category}
                    </th>
                    <td className="p-2 text-right tabular-nums">{r.assets}</td>
                    <td className="p-2 text-right tabular-nums">{money(r.gross)}</td>
                    <td className="p-2 text-right tabular-nums">{money(r.accumulated)}</td>
                    <td className="p-2 text-right tabular-nums">{money(r.book_value)}</td>
                    <td className="p-2 text-right tabular-nums">{money(r.posted)}</td>
                    <td className={`p-2 text-right tabular-nums ${Number(r.planned) > 0 ? "text-warning-text" : ""}`}>
                      {money(r.planned)}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="font-medium">
                  <th scope="row" className="p-2 text-left">
                    {t("fixedAssets.total")}
                  </th>
                  <td className="p-2 text-right tabular-nums">{reg.rows.reduce((s, r) => s + r.assets, 0)}</td>
                  <td className="p-2 text-right tabular-nums">{money(sum("gross"))}</td>
                  <td className="p-2 text-right tabular-nums">{money(sum("accumulated"))}</td>
                  <td className="p-2 text-right tabular-nums">{money(sum("book_value"))}</td>
                  <td className="p-2 text-right tabular-nums">{money(sum("posted"))}</td>
                  <td className="p-2 text-right tabular-nums">{money(toPost)}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
