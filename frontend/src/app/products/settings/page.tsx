import type { Metadata } from "next";

import { ApiErrorState, ControlPanel } from "@/components/ui";
import { getT } from "@/i18n/server";
import { productReferences, type ReferenceRow } from "@/lib/api";
import { NoEntity, currentEntity } from "@/lib/entity";

import { ReferenceForm } from "./reference-form";

export async function generateMetadata(): Promise<Metadata> {
  return { title: (await getT()).t("products.settings.title") };
}

/** A06 — units of measure and categories of the entity (products.admin to edit). */
export default async function ProductSettingsPage() {
  const { t } = await getT();
  let entityId: number;
  let units: ReferenceRow[];
  let categories: ReferenceRow[];
  try {
    const entity = await currentEntity();
    if (!entity) throw new NoEntity();
    entityId = entity.id;
    [units, categories] = await Promise.all([
      productReferences("units", entity.id),
      productReferences("categories", entity.id),
    ]);
  } catch (error) {
    return <ApiErrorState error={error instanceof NoEntity ? t("errors.noEntity") : error} />;
  }
  const block = (kind: "units" | "categories", rows: ReferenceRow[]) => (
    <section className="card p-4" aria-labelledby={`h-${kind}`}>
      <h2 id={`h-${kind}`} className="mb-3 text-lg font-semibold">
        {t(`products.settings.${kind}`)}
      </h2>
      <ul className="divide-y divide-line">
        {rows.map((r) => (
          <li key={r.id} className="py-2">
            <ReferenceForm entityId={entityId} kind={kind} row={r} />
          </li>
        ))}
        <li className="pt-3">
          <p className="mb-1 text-sm font-medium">{t("products.settings.add")}</p>
          <ReferenceForm entityId={entityId} kind={kind} />
        </li>
      </ul>
    </section>
  );
  return (
    <>
      <ControlPanel
        crumbs={[{ label: t("products.title"), href: "/products" }, { label: t("products.settings.title") }]}
      />
      <div className="grid gap-4 p-4 lg:grid-cols-2">
        {block("units", units)}
        {block("categories", categories)}
      </div>
    </>
  );
}
