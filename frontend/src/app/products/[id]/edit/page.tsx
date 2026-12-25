import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { product as getProduct, productReferences, type ProductRow, type ReferenceRow } from "@/lib/api";

import { ProductForm } from "../../product-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("products.edit") };
}

export default async function EditProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const { t } = await getT();
  let p: ProductRow;
  let units: ReferenceRow[];
  let categories: ReferenceRow[];
  try {
    p = await getProduct(id);
    [units, categories] = await Promise.all([
      productReferences("units", p.entity_id),
      productReferences("categories", p.entity_id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error} />;
  }
  return (
    <>
      <ControlPanel
        crumbs={[
          { label: t("products.title"), href: "/products" },
          { label: p.name, href: `/products/${p.id}` },
          { label: t("products.edit") },
        ]}
      />
      <div className="mx-auto max-w-[900px] p-4">
        <ProductForm
          entityId={p.entity_id}
          currency={p.currency}
          units={units}
          categories={categories}
          product={p}
          showPurchase={p.purchase_price !== null || p.allowed_actions.includes("update")}
        />
      </div>
    </>
  );
}
