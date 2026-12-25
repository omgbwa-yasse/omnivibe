"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request, type ProductRow } from "@/lib/api";

const FIELDS = [
  "kind",
  "code",
  "name",
  "description",
  "category_id",
  "unit_id",
  "sale_price",
  "purchase_price",
  "currency",
  "barcode",
];

function body(form: FormData) {
  const out: Record<string, unknown> = formObject(form, FIELDS);
  for (const k of ["category_id", "unit_id"]) out[k] = out[k] ? Number(out[k]) : null;
  if (!form.has("purchase_price")) delete out.purchase_price;
  return out;
}

/** A01 — create. */
export async function createProduct(_prev: FormState, form: FormData): Promise<FormState> {
  let id: string;
  try {
    id = (
      await request<ProductRow>("POST", "/products/items", {
        ...body(form),
        entity_id: Number(form.get("entity_id")),
      })
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/products/${id}`);
}

/** A02, A03 — edit (prices included). */
export async function updateProduct(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const data = body(form);
  delete data.code;
  try {
    await request("PATCH", `/products/items/${encodeURIComponent(id)}`, data);
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/products/${id}`);
}

/** A04, A05. */
export async function productTransition(_prev: FormState, form: FormData): Promise<FormState> {
  const id = String(form.get("id") ?? "");
  const action = form.get("action") === "restore" ? "restore" : "archive";
  try {
    await request("POST", `/products/items/${encodeURIComponent(id)}/${action}`);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t(`products.done.${action}`) };
}

/** A06 — unit of measure or category. */
export async function saveReference(_prev: FormState, form: FormData): Promise<FormState> {
  const kind = form.get("kind") === "categories" ? "categories" : "units";
  const id = String(form.get("id") ?? "");
  const data = {
    ...formObject(form, ["code", "label_fr", "label_en"]),
    entity_id: Number(form.get("entity_id")),
    is_active: form.get("is_active") === "on",
  };
  try {
    await request(id ? "PATCH" : "POST", `/products/${kind}${id ? `/${id}` : ""}`, data);
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("products.settings.saved") };
}
