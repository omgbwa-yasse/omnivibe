"use server";

import { redirect } from "next/navigation";

import { API_URL } from "@/lib/api";

/** Add-on portal — public booking and sale pages (tickets, appointments, trips). No Omni account. */
export type ShopItem = {
  id: string;
  title: string;
  subtitle: string;
  date: string | null;
  when: string;
  price: string | null;
  left: number | null;
};
export type ShopField = {
  name: string;
  label: string;
  type: "text" | "textarea" | "select" | "date";
  required?: boolean;
  source?: "options";
  depends?: string[];
  options?: { value: string; label: string }[];
};
export type Shop = {
  id: string;
  title: string;
  entity: string;
  currency: string;
  items: ShopItem[];
  max_quantity: number;
  fields: ShopField[];
};
export type Order = {
  token: string;
  status: "pending" | "paid" | "expired" | "failed";
  status_label: string;
  title: string;
  quantity: number;
  amount: string;
  currency: string;
  entity: string;
  records: { kind: string; id: string; label: string }[];
  message: string;
  expires_at: string;
  offer: string;
};

const ok = (s: string) => /^[\w-]+$/.test(s);

async function call(entity: number, path: string, body?: unknown) {
  const res = await fetch(`${API_URL}/client_portal/${entity}${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json", "Accept-Language": "fr" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  const first = Object.values((data ?? {}) as Record<string, unknown>)[0];
  return { status: res.status, data, error: Array.isArray(first) ? String(first[0]) : String(first ?? "Erreur.") };
}

export async function readShop(entity: number, offer: string): Promise<Shop | null> {
  if (!Number.isInteger(entity) || !ok(offer)) return null;
  const r = await call(entity, `/shop/${offer}`);
  return r.status === 200 ? r.data : null;
}

export async function shopOptions(
  entity: number,
  offer: string,
  item: string,
  field: string,
  params: Record<string, string>,
): Promise<{ value: string; label: string }[]> {
  if (!ok(offer) || !ok(item) || !ok(field)) return [];
  const q = new URLSearchParams(params).toString();
  const r = await call(entity, `/shop/${offer}/${item}/options/${field}${q ? `?${q}` : ""}`);
  return r.status === 200 ? r.data.options : [];
}

export async function placeOrder(entity: number, offer: string, data: Record<string, string>) {
  if (!ok(offer)) return { error: "Page inconnue." };
  const r = await call(entity, `/shop/${offer}`, data);
  if (r.status !== 201) return { error: r.error };
  redirect(`/booking/${entity}/order/${r.data.token}`);
}

export async function readOrder(entity: number, token: string): Promise<Order | null> {
  if (!/^[0-9a-f-]{36}$/i.test(token)) return null;
  const r = await call(entity, `/order/${token}`);
  return r.status === 200 ? r.data : null;
}

export async function payOrder(form: FormData) {
  const entity = Number(form.get("entity"));
  const token = String(form.get("token"));
  const r = await call(entity, `/order/${token}`, {});
  const pay = String(r.data?.url ?? "").match(/\/payer\/([0-9a-f-]{36})/i)?.[1];
  redirect(r.status === 200 && pay ? `/payer/${pay}` : `/booking/${entity}/order/${token}`);
}
