import type { Metadata } from "next";
import Link from "next/link";
import { Plus, Search, Settings2 } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel, EmptyState, Pager } from "@/components/ui";
import { getT } from "@/i18n/server";
import { productReferences, productsPage, type Page, type ProductRow, type ReferenceRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";
import { ConfirmButton } from "@/components/confirm-button";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("products.title") };
}

type Search = { q?: string; page?: string; kind?: string; category?: string; state?: string };

/** A07 — the catalogue. */
export default async function ProductsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const sp = await searchParams;
  const { t, intl } = await getT();
  const page = Math.max(1, Number.parseInt(sp.page ?? "1", 10) || 1);
  let result: Page<ProductRow>;
  let categories: ReferenceRow[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    [result, categories] = await Promise.all([
      productsPage(entity.id, { q: sp.q, kind: sp.kind, category: sp.category, state: sp.state }, page),
      productReferences("categories", entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const href = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...sp, ...over })) if (v) p.set(k, String(v));
    return `/products?${p}`;
  };
  const money = (v: string, cur: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: cur }).format(Number(v));
  const tab = (active: boolean) =>
    `rounded-md px-3 py-1 text-sm font-medium ${active ? "bg-brand-subtle text-brand" : "text-muted hover:text-fg"}`;

  return (
    <>
      <ControlPanel
        favorites
        crumbs={[{ label: t("products.title") }]}
        actions={
          <div className="flex gap-2">
            <Link href="/products/settings" className="btn-secondary">
              <Settings2 className="size-4" aria-hidden /> {t("products.settings.title")}
            </Link>
            <Link href="/products/new" className="btn-primary">
              <Plus className="size-4" aria-hidden /> {t("products.new")}
            </Link>
          </div>
        }
      >
        <form role="search" className="relative w-64">
          {sp.kind && <input type="hidden" name="kind" value={sp.kind} />}
          {sp.state && <input type="hidden" name="state" value={sp.state} />}
          <label htmlFor="q" className="sr-only">
            {t("products.searchPlaceholder")}
          </label>
          <Search className="pointer-events-none absolute start-2 top-2 size-4 text-muted" aria-hidden />
          <input
            id="q"
            name="q"
            defaultValue={sp.q}
            type="search"
            placeholder={t("products.searchPlaceholder")}
            className="input ps-8"
          />
        </form>
        <Pager {...result} href={(p) => href({ page: String(p) })} />
      </ControlPanel>

      <div className="flex flex-wrap gap-2 px-4 pt-4">
        <nav
          aria-label={t("products.col.kind")}
          className="inline-flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {([undefined, "product", "service"] as const).map((k) => (
            <Link
              key={k ?? "all"}
              href={href({ kind: k, page: undefined })}
              aria-current={sp.kind === k ? "page" : undefined}
              className={tab(sp.kind === k)}
            >
              {k ? t(`products.kind.${k}`) : t("common.all")}
            </Link>
          ))}
        </nav>
        <nav
          aria-label={t("products.state")}
          className="inline-flex gap-1 rounded-lg border border-line bg-surface p-0.5"
        >
          {([undefined, "archived"] as const).map((s) => (
            <Link
              key={s ?? "active"}
              href={href({ state: s, page: undefined })}
              aria-current={sp.state === s ? "page" : undefined}
              className={tab(sp.state === s)}
            >
              {t(s ? "products.archived" : "products.active")}
            </Link>
          ))}
        </nav>
        {categories.length > 0 && (
          <form className="inline-flex items-center gap-1 text-sm">
            {sp.kind && <input type="hidden" name="kind" value={sp.kind} />}
            {sp.q && <input type="hidden" name="q" value={sp.q} />}
            {sp.state && <input type="hidden" name="state" value={sp.state} />}
            <label htmlFor="cat" className="text-muted">
              {t("products.col.category")}
            </label>
            <select id="cat" name="category" defaultValue={sp.category ?? ""} className="input h-8 py-0">
              <option value="">{t("common.all")}</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
            <ConfirmButton className="btn-secondary h-8">{t("products.filter")}</ConfirmButton>
          </form>
        )}
      </div>

      <div className="p-4">
        {result.rows.length === 0 ? (
          <div className="card">
            <EmptyState title={t("products.empty")} />
          </div>
        ) : (
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-muted">
                  <th className="px-3 py-2 text-start font-medium">{t("products.col.code")}</th>
                  <th className="px-3 py-2 text-start font-medium">{t("products.col.name")}</th>
                  <th className="px-3 py-2 text-start font-medium">{t("products.col.category")}</th>
                  <th className="px-3 py-2 text-start font-medium">{t("products.col.unit")}</th>
                  <th className="px-3 py-2 text-end font-medium">{t("products.col.salePrice")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {result.rows.map((p) => (
                  <tr key={p.id}>
                    <td className="px-3 py-2 font-mono text-xs">{p.code}</td>
                    <td className="px-3 py-2">
                      <Link href={`/products/${p.id}`} className="font-medium text-brand hover:underline">
                        {p.name}
                      </Link>{" "}
                      {p.kind === "service" && <Badge tone="info">{t("products.kind.service")}</Badge>}
                    </td>
                    <td className="px-3 py-2">{p.category?.label ?? "—"}</td>
                    <td className="px-3 py-2">{p.unit.label}</td>
                    <td className="px-3 py-2 text-end tabular-nums">{money(p.sale_price, p.currency)}</td>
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
