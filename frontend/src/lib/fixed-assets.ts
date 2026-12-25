import "server-only";

import { request } from "./api";

/** Module 30 — fixed assets: types and reads. */

export type Category = {
  id: number;
  code: string;
  label: string;
  asset_account: string;
  depreciation_account: string;
  expense_account: string;
  disposal_expense_account: string;
  disposal_income_account: string;
  method: "linear" | "declining" | "none";
  years: number;
  is_active: boolean;
};
export type AssetState = "draft" | "in_service" | "disposed" | "scrapped";
export type Asset = {
  id: string;
  number: string;
  name: string;
  category_id: number;
  category: string;
  state: AssetState;
  acquisition_date: string;
  in_service_date: string | null;
  cost: string;
  gross: string;
  accumulated: string;
  book_value: string;
  method: Category["method"];
  years: number;
  location: string;
  holder: string;
  parent_id: string;
};
export type PlanLine = {
  id: string;
  year: number;
  date: string;
  amount: string;
  cumulative: string;
  book_value: string;
  state: "planned" | "posted";
  entry_number: string;
};
export type AssetDetail = Asset & {
  salvage_value: string;
  revaluation: string;
  supplier: string;
  invoice_reference: string;
  serial_number: string;
  section_code: string;
  note: string;
  parent: string;
  disposal_date: string | null;
  disposal_price: string | null;
  disposal_result: string | null;
  disposal_reason: string;
  disposal_entry: string;
  plan: PlanLine[];
  components: Asset[];
  revaluations: { date: string; previous_value: string; new_value: string; reason: string; entry_number: string }[];
  can: string[];
};
export type RegisterRow = {
  category: string;
  assets: number;
  gross: string;
  accumulated: string;
  book_value: string;
  posted: string;
  planned: string;
};
export type CountStatus = "pending" | "found" | "damaged" | "missing";
export type Inventory = {
  id: string;
  name: string;
  date: string;
  location: string;
  state: "open" | "closed";
  tally: Record<CountStatus, number>;
};
export type InventoryDetail = Inventory & {
  counts: {
    id: string;
    asset_id: string;
    number: string;
    name: string;
    location: string;
    status: CountStatus;
    location_seen: string;
    note: string;
  }[];
  can: string[];
};

const q = (params: Record<string, string | number | undefined | null>) =>
  new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "") as [string, string][],
  ).toString();

const B = "/fixed-assets";
export const categoriesOf = (entity: number, all = false) =>
  request<{ data: Category[]; can: string[] }>("GET", `${B}/categories?${q({ entity, state: all ? "all" : "" })}`);
export const assetsOf = (entity: number, f: { state?: string; category?: string; q?: string } = {}) =>
  request<{ data: Asset[]; total: number; can: string[] }>("GET", `${B}/assets?${q({ entity, ...f })}`);
export const assetDetail = (id: string) => request<AssetDetail>("GET", `${B}/assets/${encodeURIComponent(id)}`);
export const assetRegister = (entity: number, year: number) =>
  request<{ year: number; rows: RegisterRow[]; can: string[] }>("GET", `${B}/register?${q({ entity, year })}`);
export const inventoriesOf = (entity: number) =>
  request<{ data: Inventory[]; can: string[] }>("GET", `${B}/inventories?entity=${entity}`);
export const inventoryDetail = (id: string) =>
  request<InventoryDetail>("GET", `${B}/inventories/${encodeURIComponent(id)}`);
