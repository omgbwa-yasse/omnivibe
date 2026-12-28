import { NextResponse, type NextRequest } from "next/server";

import { API_URL } from "@/lib/api";

/**
 * Public websites of module 130: /s/<site>/<path> is relayed to Django, which renders the escaped page
 * (no token is sent: visitors are anonymous). Cookies (cart of the shop add-on) and form posts pass through.
 */
async function relay(req: NextRequest, params: Promise<{ path: string[] }>) {
  const parts = (await params).path;
  const slug = parts[0];
  const rest = parts.slice(1).map(encodeURIComponent).join("/");
  const url = `${API_URL}/s/${encodeURIComponent(slug)}/${rest}${req.nextUrl.search}`;
  const headers: Record<string, string> = { "X-Omni-Site-Base": `/s/${slug}` };
  for (const h of ["cookie", "content-type", "accept-language", "referer", "origin", "user-agent"]) {
    const v = req.headers.get(h);
    if (v) headers[h] = v;
  }
  const ip = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim();
  if (ip) headers["X-Forwarded-For"] = ip;
  const res = await fetch(url, {
    method: req.method,
    headers,
    body: req.method === "POST" ? await req.arrayBuffer() : undefined,
    redirect: "manual",
    cache: "no-store",
  });
  const out = new NextResponse(res.status === 304 ? null : await res.arrayBuffer(), { status: res.status });
  for (const h of ["content-type", "content-security-policy", "location", "x-content-type-options", "referrer-policy"]) {
    const v = res.headers.get(h);
    if (v) out.headers.set(h, v);
  }
  for (const c of res.headers.getSetCookie?.() ?? []) out.headers.append("set-cookie", c);
  return out;
}

type Ctx = { params: Promise<{ path: string[] }> };
export const GET = (req: NextRequest, { params }: Ctx) => relay(req, params);
export const POST = (req: NextRequest, { params }: Ctx) => relay(req, params);
