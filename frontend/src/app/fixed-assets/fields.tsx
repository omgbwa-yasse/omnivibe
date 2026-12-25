import type { TFunction } from "i18next";

import { Field, Select } from "@/components/form";
import type { AssetDetail, Category } from "@/lib/fixed-assets";

type T = TFunction;

/** Fields of the asset form; once in service only the descriptive ones are shown (RG01). */
export function AssetFields({
  t,
  categories,
  mains,
  a,
}: {
  t: T;
  categories: Category[];
  mains: { value: string; label: string }[];
  a?: AssetDetail;
}) {
  const frozen = !!a && a.state !== "draft";
  return (
    <>
      {a && <input type="hidden" name="id" value={a.id} />}
      <Field name="name" label={t("fixedAssets.name")} required defaultValue={a?.name} />
      {!frozen && (
        <>
          <Select
            name="category_id"
            label={t("fixedAssets.category")}
            required
            defaultValue={a?.category_id}
            hint={t("fixedAssets.categoryHint")}
            options={categories.map((c) => ({ value: c.id, label: c.label }))}
          />
          <Field
            name="acquisition_date"
            type="date"
            label={t("fixedAssets.acquired")}
            required
            defaultValue={a?.acquisition_date}
          />
          <Field name="cost" label={t("fixedAssets.cost")} inputMode="decimal" required defaultValue={a?.cost} />
          <Select
            name="method"
            label={t("fixedAssets.method")}
            defaultValue={a?.method ?? ""}
            placeholder={t("fixedAssets.methodFromCategory")}
            options={(["linear", "declining", "none"] as const).map((m) => ({
              value: m,
              label: t(`fixedAssets.methods.${m}`),
            }))}
          />
          <Field
            name="years"
            type="number"
            min={1}
            max={100}
            label={t("fixedAssets.years")}
            hint={t("fixedAssets.yearsHint")}
            defaultValue={a?.years}
          />
          <Field
            name="salvage_value"
            label={t("fixedAssets.salvage")}
            inputMode="decimal"
            defaultValue={a?.salvage_value ?? "0"}
          />
          {mains.length > 0 && (
            <Select
              name="parent_id"
              label={t("fixedAssets.parent")}
              hint={t("fixedAssets.parentHint")}
              defaultValue={a?.parent_id}
              placeholder={t("common.none")}
              options={mains}
            />
          )}
        </>
      )}
      <Field name="location" label={t("fixedAssets.location")} defaultValue={a?.location} />
      <Field name="holder" label={t("fixedAssets.holder")} defaultValue={a?.holder} />
      <Field name="serial_number" label={t("fixedAssets.serial")} defaultValue={a?.serial_number} />
      <Field name="supplier" label={t("fixedAssets.supplier")} defaultValue={a?.supplier} />
      <Field name="invoice_reference" label={t("fixedAssets.invoice")} defaultValue={a?.invoice_reference} />
    </>
  );
}
