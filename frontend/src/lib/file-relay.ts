import { authHeaders } from "@/lib/api";

/** Streams a file answer of the API (PDF…) to the browser; the API token stays on the server. */
export async function relayFile(url: string, init: RequestInit = {}): Promise<Response> {
  const res = await fetch(url, {
    ...init,
    headers: { ...(await authHeaders()), ...(init.headers ?? {}) },
    cache: "no-store",
  });
  if (!res.ok || !res.body) {
    const status = res.status === 403 ? 403 : res.status === 422 ? 422 : 404;
    return new Response(status === 403 ? "Forbidden" : status === 422 ? "Invalid" : "Not found", { status });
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
