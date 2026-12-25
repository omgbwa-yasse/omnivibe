"use server";

import { request } from "@/lib/api";

export type ScanLookup = {
  product: { id: string; name: string; code: string; barcode: string };
  stock: { warehouse: string; name: string; available: string }[];
  default_kind: "receipt" | "issue" | "count";
};
export type ScanDone = { product: string; kind_label: string; quantity: string; available: string; warehouse: string };

function message(err: unknown): string {
  const e = err as { message?: string; body?: { message?: string } };
  return e?.body?.message ?? e?.message ?? "Erreur";
}

export async function lookupCode(entity: number, code: string): Promise<{ ok?: ScanLookup; error?: string }> {
  try {
    return {
      ok: await request<ScanLookup>("GET", `/stock_barcode/lookup?entity=${entity}&code=${encodeURIComponent(code)}`),
    };
  } catch (err) {
    return { error: message(err) };
  }
}

export async function saveScan(body: {
  entity: number;
  code: string;
  kind: string;
  quantity: string;
  warehouse: string;
}): Promise<{ ok?: ScanDone; error?: string }> {
  try {
    return { ok: await request<ScanDone>("POST", "/stock_barcode/scan", body) };
  } catch (err) {
    return { error: message(err) };
  }
}
