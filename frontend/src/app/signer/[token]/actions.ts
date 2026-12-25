"use server";

import { API_URL } from "@/lib/api";

/** Add-on documents_sign — public signing page (no Omni account; the link's token is the key). */
export type PublicSigner = {
  name: string;
  order: number;
  status: string;
  status_label: string;
  signed_at: string | null;
};
export type PublicSign = {
  title: string;
  message: string;
  entity: string;
  status: "pending" | "signed" | "declined" | "expired" | "cancelled";
  status_label: string;
  expires_at: string;
  me: PublicSigner & { contact: string; declined_reason: string };
  code_needed: boolean;
  signers: PublicSigner[];
  sha256: string;
  done: boolean;
};
export type Answer = { ok: true; data: PublicSign } | { ok: false; error: string };

const valid = (token: string) => /^[0-9a-f-]{36}$/i.test(token);

async function call(token: string, path = "", body?: unknown) {
  const res = await fetch(`${API_URL}/sign/${token}${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json", "Accept-Language": "fr" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  const first = Object.values(data as Record<string, unknown>)[0];
  const error = Array.isArray(first) ? String(first[0]) : String(first ?? "Action impossible.");
  return { ok: res.ok, data, error };
}

export async function readSign(token: string): Promise<Answer> {
  if (!valid(token)) return { ok: false, error: "Lien de signature inconnu." };
  const r = await call(token);
  return r.ok ? { ok: true, data: r.data } : { ok: false, error: r.error };
}

export async function askCode(token: string): Promise<{ ok: boolean; error?: string }> {
  if (!valid(token)) return { ok: false, error: "Lien de signature inconnu." };
  const r = await call(token, "/code", {});
  return r.ok ? { ok: true } : { ok: false, error: r.error };
}

export async function submitSignature(
  token: string,
  body: { code: string; typed_name: string; signature: string; consent: boolean },
): Promise<Answer> {
  if (!valid(token)) return { ok: false, error: "Lien de signature inconnu." };
  const r = await call(token, "", body);
  return r.ok ? { ok: true, data: r.data } : { ok: false, error: r.error };
}

export async function declineSignature(token: string, reason: string): Promise<Answer> {
  if (!valid(token)) return { ok: false, error: "Lien de signature inconnu." };
  const r = await call(token, "/decline", { reason });
  return r.ok ? { ok: true, data: r.data } : { ok: false, error: r.error };
}
