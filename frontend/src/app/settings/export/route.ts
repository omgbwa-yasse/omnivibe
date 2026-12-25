import type { NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** YAML export relay (§3.9): the browser never holds the API token. */
export async function GET(request: NextRequest) {
  const entity = request.nextUrl.searchParams.get("entity") ?? "";
  const res = await fetch(`${API_URL}/config/export?entity=${encodeURIComponent(entity)}`, {
    headers: await authHeaders(),
    cache: "no-store",
  });
  if (!res.ok) return new Response("Not found", { status: res.status === 403 ? 403 : 404 });
  const headers = new Headers({
    "Content-Type": "application/yaml; charset=utf-8",
    "Cache-Control": "private, no-store",
    "X-Content-Type-Options": "nosniff",
  });
  const disposition = res.headers.get("content-disposition");
  if (disposition) headers.set("Content-Disposition", disposition);
  return new Response(await res.text(), { status: 200, headers });
}
