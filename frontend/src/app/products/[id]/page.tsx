import type { Metadata } from "next";
import Link from "next/link";
import { Pencil } from "lucide-react";

import { ApiErrorState, Badge, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { product as getProduct, productHistory, type HistoryRow, type ProductRow } from "@/lib/api";

import { TransitionButton } from "./transition-button";

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid gap-y-0.5 sm:grid-cols-[10rem_1fr] gap-2 py-1.5">
      <dt className="text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

/** Old → new prices journaled by A03 (empty for other actions). */
function prices(h: HistoryRow): Record<string, [string, string]> {
  const p = (h.details as { prices?: Record<string, [string, string]> }).prices;
  return p && typeof p === "object" ? p : {};
}

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("products.title") };
}

/** Product record: details, prices (purchase price only with the right), history. */
export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t, intl } = await getT();
  let p: ProductRow;
  let history: HistoryRow[];
  try {
    [p, history] = await Promise.all([getProduct(id), productHistory(id)]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  const money = (v: string) =>
    new Intl.NumberFormat(intl, { style: "currency", currency: p.currency }).format(Number(v));
  const when = new Intl.DateTimeFormat(intl, { dateStyle: "medium", timeStyle: "short" });
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("products.title"), href: "/products" }, { label: p.name }]}
        actions={
          <div className="flex gap-2">
            {p.allowed_actions.includes("update") && (
              <Link href={`/products/${p.id}/edit`} className="btn-secondary">
                <Pencil className="size-4" aria-hidden /> {t("products.edit")}
              </Link>
            )}
            {p.allowed_actions.includes("archive") && <TransitionButton id={p.id} action="archive" />}
            {p.allowed_actions.includes("restore") && <TransitionButton id={p.id} action="restore" />}
          </div>
        }
      />
      <div className="grid gap-4 p-4 lg:grid-cols-[2fr_1fr]">
        <section className="card p-4">
          <h1 className="mb-2 flex flex-wrap items-center gap-2 text-xl font-semibold">
            {p.name}
            <Badge tone={p.kind === "service" ? "info" : "neutral"}>{t(`products.kind.${p.kind}`)}</Badge>
            {!p.is_active && <Badge tone="warning">{t("products.archived")}</Badge>}
          </h1>
          <dl className="divide-y divide-line text-sm">
            <Row label={t("products.col.code")}>
              <span className="font-mono">{p.code}</span>
            </Row>
            <Row label={t("products.col.category")}>{p.category?.label ?? "—"}</Row>
            <Row label={t("products.col.unit")}>{p.unit.label}</Row>
            <Row label={t("products.col.salePrice")}>
              <span className="tabular-nums">{money(p.sale_price)}</span>
            </Row>
            {p.purchase_price !== null && (
              <Row label={t("products.col.purchasePrice")}>
                <span className="tabular-nums">{money(p.purchase_price)}</span>
              </Row>
            )}
            {p.purchase_price !== null && Number(p.sale_price) > 0 && (
              <Row label={t("products.margin")}>
                <span
                  className={`tabular-nums ${Number(p.sale_price) < Number(p.purchase_price) ? "text-danger-text" : ""}`}
                >
                  {money(String(Number(p.sale_price) - Number(p.purchase_price)))} (
                  {new Intl.NumberFormat(intl, { style: "percent", maximumFractionDigits: 1 }).format(
                    (Number(p.sale_price) - Number(p.purchase_price)) / Number(p.sale_price),
                  )}
                  )
                </span>
              </Row>
            )}
            <Row label={t("products.col.barcode")}>{p.barcode || "—"}</Row>
            <Row label={t("products.col.description")}>
              <span className="whitespace-pre-line">{p.description || "—"}</span>
            </Row>
          </dl>
        </section>
        <section className="card p-4" aria-labelledby="hist">
          <h2 id="hist" className="mb-2 font-semibold">
            {t("products.history")}
          </h2>
          {history.length === 0 && <p className="text-sm text-muted">{t("common.nothingYet")}</p>}
          <ol className="space-y-2 text-sm">
            {history.map((h, i) => (
              <li key={i}>
                <span className="font-medium">{t(`products.actions.${h.action}`, { defaultValue: h.action })}</span>
                <span className="block text-muted">
                  {when.format(new Date(h.at))} · {h.actor ?? t("common.system", { defaultValue: "Omni" })}
                </span>
                {Object.entries(prices(h)).map(([f, [before, after]]) => (
                  <span key={f} className="block">
                    {t(`products.priceField.${f}`)} : {before} → {after}
                  </span>
                ))}
              </li>
            ))}
          </ol>
        </section>
      </div>
    </>
  );
}
