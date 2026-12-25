"use server";

import { API_URL } from "@/lib/api";

/** Add-on payments_mobile_money — public payment page (no Omni account; the link's token is the key). */
export type PublicPayment = {
  status: "waiting" | "sent" | "successful" | "failed" | "expired";
  status_label: string;
  message: string;
  entity: string;
  amount: string;
  currency: string;
  label: string;
  number: string;
  operators: string[];
  provider: string;
  demo: boolean;
  expires_at: string;
  phone: string;
  return_url: string;
  card?: {
    enabled: boolean;
    provider?: string;
    demo?: boolean;
    status?: "pending" | "paid" | "failed" | "expired" | null;
    message?: string;
    redirect_url?: string;
  };
};

type Answer = { ok: true; data: PublicPayment } | { ok: false; error: string };

async function call(token: string, path = "", body?: unknown): Promise<Answer> {
  if (!/^[0-9a-f-]{36}$/i.test(token)) return { ok: false, error: "Lien de paiement inconnu." };
  const res = await fetch(`${API_URL}/pay/${token}${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json", "Accept-Language": "fr" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (res.ok) return { ok: true, data };
  const first = Object.values(data as Record<string, unknown>)[0];
  return { ok: false, error: Array.isArray(first) ? String(first[0]) : String(first ?? "Paiement impossible.") };
}

export async function readPayment(token: string) {
  return call(token);
}

export async function startPayment(token: string, phone: string, operator: string) {
  return call(token, "", { phone, operator });
}

export async function demoAnswer(token: string, approve: boolean) {
  return call(token, "/demo", { approve });
}

/** Add-on payments_card: open a card checkout for the same link. */
export async function startCard(token: string) {
  return call(token, "/card", {});
}

export async function cardDemoAnswer(token: string, approve: boolean) {
  return call(token, "/card/demo", { approve });
}
