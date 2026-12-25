"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { formObject, toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** Module 30 — server actions; Django checks rights and rules (RG01–RG08). */
async function run(call: () => Promise<unknown>, okKey = "finance.saved"): Promise<FormState> {
  try {
    await call();
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t(okKey) };
}

const enc = (form: FormData, key = "id") => encodeURIComponent(String(form.get(key) ?? ""));
const ASSET_FIELDS = [
  "entity_id",
  "name",
  "category_id",
  "parent_id",
  "acquisition_date",
  "cost",
  "salvage_value",
  "method",
  "years",
  "supplier",
  "invoice_reference",
  "serial_number",
  "location",
  "holder",
  "section_code",
  "note",
];

export async function createAsset(_p: FormState, form: FormData): Promise<FormState> {
  let id = "";
  try {
    id = (await request<{ id: string }>("POST", "/fixed-assets/assets", formObject(form, ASSET_FIELDS))).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/fixed-assets/${id}`);
}

export async function updateAsset(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("PATCH", `/fixed-assets/assets/${enc(form)}`, formObject(form, ASSET_FIELDS)));
}

export async function deleteAsset(_p: FormState, form: FormData): Promise<FormState> {
  try {
    await request("DELETE", `/fixed-assets/assets/${enc(form)}`);
  } catch (err) {
    return toFormState(err);
  }
  redirect("/fixed-assets");
}

const ACTIONS = ["in-service", "dispose", "scrap", "revalue"];

export async function assetAction(_p: FormState, form: FormData): Promise<FormState> {
  const action = String(form.get("action"));
  if (!ACTIONS.includes(action)) return { error: "?" };
  return run(() =>
    request(
      "POST",
      `/fixed-assets/assets/${enc(form)}/${action}`,
      formObject(form, ["date", "price", "counterpart_account", "reason", "new_value"]),
    ),
  );
}

export async function postDepreciation(_p: FormState, form: FormData): Promise<FormState> {
  let posted = { lines: 0 };
  try {
    posted = await request<{ lines: number }>(
      "POST",
      "/fixed-assets/depreciation",
      formObject(form, ["entity_id", "until"]),
    );
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: (await getT()).t("fixedAssets.posted", { count: posted.lines }) };
}

export async function saveCategory(_p: FormState, form: FormData): Promise<FormState> {
  const body = formObject(form, [
    "entity_id",
    "code",
    "label",
    "asset_account",
    "depreciation_account",
    "expense_account",
    "disposal_expense_account",
    "disposal_income_account",
    "method",
    "years",
  ]);
  return run(() =>
    form.get("id")
      ? request("PATCH", `/fixed-assets/categories/${enc(form)}`, body)
      : request("POST", "/fixed-assets/categories", body),
  );
}

export async function setCategoryActive(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("PATCH", `/fixed-assets/categories/${enc(form)}`, { is_active: form.get("active") === "true" }),
  );
}

export async function openInventory(_p: FormState, form: FormData): Promise<FormState> {
  let id = "";
  try {
    id = (
      await request<{ id: string }>(
        "POST",
        "/fixed-assets/inventories",
        formObject(form, ["entity_id", "name", "date", "location"]),
      )
    ).id;
  } catch (err) {
    return toFormState(err);
  }
  redirect(`/fixed-assets/inventories/${id}`);
}

export async function recordCount(_p: FormState, form: FormData): Promise<FormState> {
  return run(() =>
    request("PATCH", `/fixed-assets/counts/${enc(form)}`, formObject(form, ["status", "location_seen", "note"])),
  );
}

export async function closeInventory(_p: FormState, form: FormData): Promise<FormState> {
  return run(() => request("POST", `/fixed-assets/inventories/${enc(form)}/close`, {}));
}
