"use client";

import { useActionState } from "react";
import { Save } from "lucide-react";

import { ActionForm, Field, FormAlert, Select, TextArea, fieldError, type FormState } from "@/components/form";
import { useT } from "@/i18n/client";
import type { ProductRow, ReferenceRow } from "@/lib/api";

import { createProduct, updateProduct } from "./actions";

/** A01 create / A02–A03 edit. Inactive units and categories are offered only if the product already uses them. */
export function ProductForm({
  entityId,
  currency,
  units,
  categories,
  product,
  showPurchase,
}: {
  entityId: number;
  currency: string;
  units: ReferenceRow[];
  categories: ReferenceRow[];
  product?: ProductRow;
  showPurchase: boolean;
}) {
  const { t } = useT();
  const [state, action, pending] = useActionState<FormState, FormData>(product ? updateProduct : createProduct, {});
  const err = (f: string) => fieldError(state, f);
  const usable = (rows: ReferenceRow[], current?: number) => rows.filter((r) => r.is_active || r.id === current);
  return (
    <ActionForm action={action} state={state} className="card grid gap-3 p-4 sm:grid-cols-2" noValidate>
      <div className="sm:col-span-2">
        <FormAlert state={state} />
      </div>
      <input type="hidden" name="entity_id" value={entityId} />
      {product && <input type="hidden" name="id" value={product.id} />}
      <Select
        name="kind"
        label={t("products.col.kind")}
        defaultValue={product?.kind ?? "product"}
        error={err("kind")}
        options={[
          { value: "product", label: t("products.kind.product") },
          { value: "service", label: t("products.kind.service") },
        ]}
      />
      <Field
        name="code"
        label={t("products.col.code")}
        defaultValue={product?.code}
        disabled={!!product}
        hint={product ? undefined : t("products.codeHint")}
        error={err("code")}
      />
      <Field
        name="name"
        label={t("products.col.name")}
        required
        defaultValue={product?.name}
        error={err("name")}
        className="sm:col-span-2"
      />
      <Select
        name="unit_id"
        label={t("products.col.unit")}
        defaultValue={product?.unit.id ?? ""}
        error={err("unit")}
        options={[
          { value: "", label: t("products.defaultUnit") },
          ...usable(units, product?.unit.id).map((u) => ({ value: u.id, label: u.label })),
        ]}
      />
      <Select
        name="category_id"
        label={t("products.col.category")}
        defaultValue={product?.category?.id ?? ""}
        error={err("category")}
        options={[
          { value: "", label: "—" },
          ...usable(categories, product?.category?.id).map((c) => ({ value: c.id, label: c.label })),
        ]}
      />
      <Field
        name="sale_price"
        label={t("products.col.salePrice")}
        inputMode="decimal"
        defaultValue={product?.sale_price ?? ""}
        error={err("sale_price")}
      />
      <Field
        name="currency"
        label={t("products.col.currency")}
        maxLength={3}
        defaultValue={product?.currency ?? currency}
        error={err("currency")}
      />
      {showPurchase && (
        <Field
          name="purchase_price"
          label={t("products.col.purchasePrice")}
          inputMode="decimal"
          defaultValue={product?.purchase_price ?? ""}
          error={err("purchase_price")}
        />
      )}
      <Field name="barcode" label={t("products.col.barcode")} defaultValue={product?.barcode} error={err("barcode")} />
      <TextArea
        name="description"
        label={t("products.col.description")}
        rows={3}
        defaultValue={product?.description}
        error={err("description")}
        className="sm:col-span-2"
      />
      <div className="sm:col-span-2">
        <button type="submit" className="btn-primary" disabled={pending}>
          <Save className="size-4" aria-hidden /> {t("common.save")}
        </button>
      </div>
    </ActionForm>
  );
}
