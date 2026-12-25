"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { API_URL } from "@/lib/api";

/** Add-on portal — customer space. The session key lives only in an httpOnly cookie, per entity. */
export type PortalRow = {
  id: string;
  title: string;
  ref: string;
  status: string;
  date: string | null;
  amount: string | null;
  files: { field: string; name: string }[];
  pay?: boolean;
  due?: string;
};
export type PortalFormSpec = {
  id: string;
  title: string;
  fields: {
    name: string;
    label: string;
    type: "text" | "textarea" | "select" | "date";
    required?: boolean;
    options: { value: string; label: string }[];
  }[];
};
export type PortalSection = {
  module: string;
  kind: string;
  title: string;
  rows: PortalRow[];
  forms?: PortalFormSpec[];
};
export type FormAnswer = { ok?: string; error?: string };
export type PortalData = {
  contact: { name: string; email: string; phone: string };
  entity: { id: number; name: string; currency: string };
  welcome: string;
  sections: PortalSection[];
  can_pay: boolean;
};
export type Step = { step: "ident" | "code"; ident?: string; error?: string; info?: string };

const cookieName = (entity: number) => `omni_portal_${entity}`;

function entityId(raw: string): number {
  const n = Number(raw);
  return Number.isInteger(n) && n > 0 ? n : 0;
}

async function call(entity: number, path: string, init: { method?: string; body?: unknown; key?: string } = {}) {
  const res = await fetch(`${API_URL}/client_portal/${entity}${path}`, {
    method: init.method ?? (init.body === undefined ? "GET" : "POST"),
    headers: {
      "Content-Type": "application/json",
      "Accept-Language": "fr",
      ...(init.key ? { "X-Portal-Session": init.key } : {}),
    },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  return { status: res.status, data };
}

function firstError(data: unknown, fallback: string): string {
  const first = Object.values((data ?? {}) as Record<string, unknown>)[0];
  return Array.isArray(first) ? String(first[0]) : first ? String(first) : fallback;
}

export async function portalInfo(raw: string): Promise<{ name: string; welcome: string } | null> {
  const entity = entityId(raw);
  if (!entity) return null;
  const r = await call(entity, "");
  return r.status === 200 ? r.data : null;
}

export async function sessionKey(entity: number): Promise<string> {
  return (await cookies()).get(cookieName(entity))?.value ?? "";
}

/** null when not signed in (or the session expired). */
export async function portalData(raw: string): Promise<PortalData | null> {
  const entity = entityId(raw);
  const key = entity ? await sessionKey(entity) : "";
  if (!key) return null;
  const r = await call(entity, "/me", { key });
  return r.status === 200 ? r.data : null;
}

export async function signInStep(prev: Step, form: FormData): Promise<Step> {
  const entity = entityId(String(form.get("entity")));
  const ident = String(form.get("ident") ?? prev.ident ?? "").trim();
  if (prev.step === "ident" || form.get("again")) {
    const r = await call(entity, "/code", { body: { ident } });
    if (r.status !== 200) return { step: "ident", ident, error: firstError(r.data, "Envoi impossible.") };
    return { step: "code", ident, info: String(r.data.message) };
  }
  const r = await call(entity, "/login", { body: { ident, code: String(form.get("code") ?? "") } });
  if (r.status !== 200) return { step: "code", ident, error: firstError(r.data, "Code incorrect.") };
  (await cookies()).set(cookieName(entity), String(r.data.session), {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: `/customer-portal/${entity}`,
    maxAge: 60 * 60 * 24 * 90,
  });
  redirect(`/customer-portal/${entity}`);
}

export async function signOut(form: FormData) {
  const entity = entityId(String(form.get("entity")));
  const key = await sessionKey(entity);
  if (key) await call(entity, "/me", { method: "DELETE", key });
  (await cookies()).delete({ name: cookieName(entity), path: `/customer-portal/${entity}` });
  redirect(`/customer-portal/${entity}`);
}

export async function payNow(form: FormData) {
  const entity = entityId(String(form.get("entity")));
  const kind = String(form.get("kind") ?? "omni_payments.payment");
  const r = await call(entity, `/pay/${encodeURIComponent(kind)}/${encodeURIComponent(String(form.get("payment")))}`, {
    method: "POST",
    key: await sessionKey(entity),
  });
  const url = String(r.data?.url ?? "");
  const token = url.match(/\/payer\/([0-9a-f-]{36})/i)?.[1];
  redirect(r.status === 200 && token ? `/payer/${token}` : `/customer-portal/${entity}?erreur=paiement`);
}

export async function submitPortalForm(_prev: FormAnswer, form: FormData): Promise<FormAnswer> {
  const entity = entityId(String(form.get("entity")));
  const formId = String(form.get("form_id") ?? "");
  if (!/^[\w-]+$/.test(formId)) return { error: "Formulaire inconnu." };
  const data: Record<string, string> = {};
  for (const [k, v] of form.entries())
    if (!["entity", "form_id"].includes(k) && !k.startsWith("$")) data[k] = String(v);
  const r = await call(entity, `/form/${formId}`, { body: data, key: await sessionKey(entity) });
  if (r.status === 401) redirect(`/customer-portal/${entity}`);
  return r.status === 200 ? { ok: String(r.data.message) } : { error: firstError(r.data, "Envoi impossible.") };
}
