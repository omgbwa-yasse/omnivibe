import type { Metadata } from "next";
import Link from "next/link";

import { SubmitForm } from "@/components/submit-form";
import { ApiErrorState, Badge, ControlPanel, EmptyState } from "@/components/ui";
import { getT } from "@/i18n/server";
import { currentEntity } from "@/lib/entity";
import { assetsOf, categoriesOf } from "@/lib/fixed-assets";

import { createAsset } from "./actions";
import { AssetFields } from "./fields";
import { STATE_TONE } from "./status";
import { AssetTabs } from "./tabs";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("fixedAssets.title") };
}

type Search = { state?: string; category?: string; q?: string };

/** Module 30 — asset register: gross value, accumulated depreciation, net book value. */
export default async function AssetsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const entity = await currentEntity().catch(() => null);
  if (!entity) return <EmptyState title={t("org.noEntity")} />;
  let list, cats;
  try {
    [list, cats] = await Promise.all([assetsOf(entity.id, sp), categoriesOf(entity.id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: entity.currency, maximumFractionDigits: 0 }).format(
      Number(v),
    );
  const mains = list.data
    .filter((a) => !a.parent_id && a.state !== "disposed" && a.state !== "scrapped")
    .map((a) => ({ value: a.id, label: `${a.number || "—"} ${a.name}` }));
  const create = list.can.includes("fixed_assets.manage") && cats.data.length > 0 && (
    <SubmitForm action={createAsset} label={t("fixedAssets.new")}>
      <input type="hidden" name="entity_id" value={entity.id} />
      <AssetFields t={t} categories={cats.data} mains={mains} />
    </SubmitForm>
  );
  const href = (patch: Search) => {
    const p = new URLSearchParams({ ...sp, ...patch } as Record<string, string>);
    for (const [k, v] of [...p.entries()]) if (!v) p.delete(k);
    return `/fixed-assets?${p}`;
  };
  const states = ["active", "in_service", "draft", "disposed", "scrapped", "all"];

  return (
    <>
      <ControlPanel favorites crumbs={[{ label: t("fixedAssets.title") }]}>
        <form className="flex flex-wrap items-end gap-2" role="search">
          {sp.state && <input type="hidden" name="state" value={sp.state} />}
          <input
            name="q"
            defaultValue={sp.q}
            placeholder={t("fixedAssets.search")}
            aria-label={t("fixedAssets.search")}
            className="input h-8 w-56"
          />
          <button type="submit" className="btn-secondary h-8">
            {t("common.search")}
          </button>
        </form>
        {create}
      </ControlPanel>
      <AssetTabs current="assets" />
      <div className="flex flex-col gap-4 p-4">
        <nav aria-label={t("fixedAssets.stateFilter")} className="flex flex-wrap gap-2">
          {states.map((s) => (
            <Link
              key={s}
              href={href({ state: s === "active" ? "" : s })}
              aria-current={(sp.state || "active") === s ? "page" : undefined}
              className={(sp.state || "active") === s ? "btn-primary h-8" : "btn-secondary h-8"}
            >
              {t(`fixedAssets.filter.${s}`)}
            </Link>
          ))}
        </nav>
        {cats.data.length === 0 ? (
          <EmptyState
            title={t("fixedAssets.noCategory")}
            action={
              <Link href="/fixed-assets/categories" className="btn-primary">
                {t("fixedAssets.tabs.categories")}
              </Link>
            }
          />
        ) : list.data.length === 0 ? (
          <EmptyState title={t("fixedAssets.empty")} action={create || undefined} />
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <caption className="sr-only">{t("fixedAssets.title")}</caption>
              <thead>
                <tr className="border-b border-line text-left text-muted">
                  <th scope="col" className="p-2">
                    {t("fixedAssets.number")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.name")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.category")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.location")}
                  </th>
                  <th scope="col" className="p-2">
                    {t("fixedAssets.state")}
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
                </tr>
              </thead>
              <tbody>
                {list.data.map((a) => (
                  <tr key={a.id} className="border-b border-line">
                    <td className="p-2 font-mono text-xs">{a.number || "—"}</td>
                    <th scope="row" className="p-2 text-left font-normal">
                      <Link href={`/fixed-assets/${a.id}`} className="text-brand hover:underline">
                        {a.name}
                      </Link>
                      {a.parent_id && <span className="ml-2 text-xs text-muted">{t("fixedAssets.component")}</span>}
                    </th>
                    <td className="p-2">{a.category}</td>
                    <td className="p-2">{a.location || "—"}</td>
                    <td className="p-2">
                      <Badge tone={STATE_TONE[a.state]}>{t(`fixedAssets.states.${a.state}`)}</Badge>
                    </td>
                    <td className="p-2 text-right tabular-nums">{money(a.gross)}</td>
                    <td className="p-2 text-right tabular-nums">{money(a.accumulated)}</td>
                    <td className="p-2 text-right font-medium tabular-nums">{money(a.book_value)}</td>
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
