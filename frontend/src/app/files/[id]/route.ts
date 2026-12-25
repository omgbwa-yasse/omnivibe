import type { NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/**
 * Download relay for archive files: the browser never holds the API token. Django checks the
 * right to read the document and journals the download; this route only streams the answer.
 */
const SAFE_INLINE = /^(application\/pdf|image\/(png|jpe?g|gif|webp|bmp)|text\/plain|audio\/[\w.+-]+|video\/[\w.+-]+)$/;

export async function GET(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const version = request.nextUrl.searchParams.get("version");
  const url = `${API_URL}/archives/documents/${encodeURIComponent(id)}/download${version ? `?version=${encodeURIComponent(version)}` : ""}`;
  const res = await fetch(url, { headers: await authHeaders(), cache: "no-store" });
  if (!res.ok || !res.body) {
    return new Response(res.status === 403 ? "Forbidden" : "Not found", { status: res.status === 403 ? 403 : 404 });
  }
  const headers = new Headers();
  for (const h of ["content-type", "content-disposition", "content-length"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  // ?inline=1: shown in the record's preview, only for types a browser renders safely.
  const type = (res.headers.get("content-type") ?? "").split(";")[0].trim().toLowerCase();
  if (request.nextUrl.searchParams.get("inline") === "1" && SAFE_INLINE.test(type)) {
    const disposition = (headers.get("content-disposition") ?? "").replace(/^attachment/i, "inline");
    headers.set("content-disposition", disposition || "inline");
    if (type === "text/plain") headers.set("Content-Security-Policy", "sandbox; default-src 'none'");
  }
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Cache-Control", "private, no-store");
  return new Response(res.body, { status: 200, headers });
}
