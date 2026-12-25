"use server";

import { request } from "@/lib/api";

type Page = { data: Record<string, unknown>[]; total: number };

/**
 * One page of the universal picker read from the API (search `q`, A–Z `starts`, 12 rows a page),
 * with the caller's own token: it never sees more than the list screen would show.
 */
export async function pickerPage(
  endpoint: string,
  labelField: string,
  entity: number | undefined,
  q: string,
  starts: string,
  offset: number,
  limit = 12,
  extra: Record<string, string> = {},
): Promise<{ rows: { value: string; label: string }[]; total: number }> {
  if (!/^[a-z0-9_/-]+$/i.test(endpoint) || endpoint.includes("..")) return { rows: [], total: 0 };
  const qs = new URLSearchParams({ limit: String(limit), offset: String(Math.max(0, offset)) });
  for (const [k, v] of Object.entries(extra)) if (/^[a-z_]+$/.test(k)) qs.set(k, v);
  if (entity) qs.set("entity", String(entity));
  if (q) qs.set("q", q.slice(0, 100));
  if (starts) qs.set("starts", starts.slice(0, 1));
  try {
    const page = await request<Page>("GET", `/${endpoint}?${qs.toString()}`);
    return {
      rows: page.data.map((r) => ({
        value: String(r.id),
        label: String(r[labelField] ?? r._label ?? r.name ?? r.id),
      })),
      total: page.total ?? page.data.length,
    };
  } catch {
    return { rows: [], total: 0 };
  }
}
