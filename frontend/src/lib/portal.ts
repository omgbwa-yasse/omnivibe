import "server-only";

import { cookies } from "next/headers";

import { API_URL } from "./api";

/**
 * Public portal of the historical archives (add-on of module 136). It calls /api/v1/portal/<entity>/… without
 * the ERP token; an online reader's own token lives in an httpOnly cookie per entity and never reaches the
 * browser's scripts.
 */
export const portalCookie = (entity: number | string) => `omni_portal_${entity}`;

export class PortalError extends Error {
  constructor(
    public status: number,
    public data: { message?: string; [k: string]: unknown },
  ) {
    super(data.message ?? `HTTP ${status}`);
  }
}

export async function portalFetch<T>(
  entity: number | string,
  path: string,
  init: { method?: string; body?: unknown; auth?: boolean } = {},
): Promise<T> {
  const headers: Record<string, string> = { "Accept-Language": "fr" };
  if (init.body !== undefined) headers["Content-Type"] = "application/json";
  if (init.auth) {
    const token = (await cookies()).get(portalCookie(entity))?.value;
    if (token) headers["X-Portal-Token"] = token;
  }
  const res = await fetch(`${API_URL}/portal/${entity}${path}`, {
    method: init.method ?? "GET",
    headers,
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new PortalError(res.status, data);
  return data as T;
}

/** Django business errors: {field: ["[RG43] message"]} → readable text without the rule code. */
export function portalMessage(e: unknown): { error: string; fields?: Record<string, string[]> } {
  if (e instanceof PortalError) {
    const { message, ...fields } = e.data;
    const clean = Object.fromEntries(
      Object.entries(fields)
        .filter(([, v]) => Array.isArray(v))
        .map(([k, v]) => [k, (v as string[]).map((m) => m.replace(/^\[[A-Z]+\d+\]\s*/, ""))]),
    );
    const first = Object.values(clean)[0]?.[0];
    return { error: message ?? first ?? "Erreur", fields: clean };
  }
  return { error: "Le portail ne répond pas, réessayez plus tard." };
}

export type Card = {
  id: number;
  reference_code: string;
  title: string;
  dates: string;
  level: string;
  creator: string;
  has_files: boolean;
  summary: string;
  caption?: string;
};

export type Home = {
  institution: string;
  title: string;
  intro: string;
  hours: string;
  allow_download: boolean;
  pages: { slug: string; title: string }[];
  news: { title: string; body: string; date: string }[];
  featured: Card[];
  fonds: Card[];
};

export type Facets = {
  levels: { code: string; name: string }[];
  creators: { id: number; name: string }[];
  terms: { code: string; name: string; kind: string }[];
  media: { code: string; name: string }[];
};

export type SearchResult = { count: number; page: number; page_size: number; results: Card[] };

export type UnitDetail = Record<string, string> & {
  id: number;
  level: string;
  creator: { id: number; name: string; history: string; dates: string } | null;
  breadcrumb: { id: number; reference_code: string; title: string }[];
  children: Card[];
  terms: { code: string; name: string; kind: string }[];
  carriers: { type: string; quantity: number; label: string }[];
  files: { id: number; filename: string; mime_type: string; size: number }[];
  allow_download: boolean;
};

export type Me = {
  full_name: string;
  email: string;
  status: string;
  status_label: string;
  card_number: string;
  valid_until: string | null;
  requests: {
    id: number;
    kind: string;
    kind_label: string;
    unit: string;
    reference_code: string;
    wanted_on: string | null;
    status: string;
    status_label: string;
    reason: string;
    number: string;
  }[];
};

export async function currentReader(entity: number | string): Promise<Me | null> {
  try {
    return await portalFetch<Me>(entity, "/me", { auth: true });
  } catch {
    return null;
  }
}
