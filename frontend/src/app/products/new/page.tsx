import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { productReferences, type ReferenceRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ProductForm } from "../product-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("products.new") };
}

export default async function NewProductPage() {
  const { t } = await getT();
  let entity: Awaited<ReturnType<typeof currentEntity>>;
  let units: ReferenceRow[];
  let categories: ReferenceRow[];
  try {
    entity = await currentEntity();
    if (!entity) throw new NoEntity();
    [units, categories] = await Promise.all([
      productReferences("units", entity.id),
      productReferences("categories", entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  return (
    <>
      <ControlPanel crumbs={[{ label: t("products.title"), href: "/products" }, { label: t("products.new") }]} />
      <div className="mx-auto max-w-[900px] p-4">
        <ProductForm
          entityId={entity.id}
          currency={entity.currency}
          units={units}
          categories={categories}
          showPurchase
        />
      </div>
    </>
  );
}
