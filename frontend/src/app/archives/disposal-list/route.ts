import type { NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/**
 * Download relay for the disposal list (bordereau d'élimination): the browser never holds the
 * API token. Django checks the right to dispose of archives and renders the PDF.
 */
export async function GET(request: NextRequest) {
  const entity = request.nextUrl.searchParams.get("entity");
  const url = `${API_URL}/archives/documents/disposal-list?entity=${encodeURIComponent(entity ?? "")}`;
  const res = await fetch(url, { headers: await authHeaders(), cache: "no-store" });
  if (!res.ok || !res.body) {
    return new Response(res.status === 403 ? "Forbidden" : "Not found", { status: res.status === 403 ? 403 : 404 });
  }
  const headers = new Headers();
  for (const h of ["content-type", "content-disposition", "content-length"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Cache-Control", "private, no-store");
  return new Response(res.body, { status: 200, headers });
}
