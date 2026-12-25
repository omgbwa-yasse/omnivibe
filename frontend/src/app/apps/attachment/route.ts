import type { NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** Download relay of a record's attachment: the browser never holds the API token; Django checks the right. */
export async function GET(request: NextRequest) {
  const p = request.nextUrl.searchParams;
  const endpoint = p.get("endpoint") ?? "";
  const id = p.get("id") ?? "";
  const aid = p.get("aid") ?? "";
  if (!/^[a-z0-9_]+(\/[a-z0-9_-]+)+$/.test(endpoint) || !/^[0-9a-f-]{1,64}$/i.test(id) || !/^\d+$/.test(aid)) {
    return new Response("Not found", { status: 404 });
  }
  const res = await fetch(`${API_URL}/${endpoint}/${id}/attachments/${aid}`, {
    headers: await authHeaders(),
    cache: "no-store",
  });
  if (!res.ok || !res.body) return new Response("Not found", { status: res.status === 403 ? 403 : 404 });
  const headers = new Headers();
  for (const h of ["content-type", "content-disposition", "content-length"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Cache-Control", "private, no-store");
  return new Response(res.body, { status: 200, headers });
}
