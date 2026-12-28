import { NextResponse, type NextRequest } from "next/server";

import { API_URL } from "@/lib/api";

/** Standalone public page of a form (module 143): /f/<address>. */
async function relay(req: NextRequest, params: Promise<{ slug: string }>) {
  const slug = encodeURIComponent((await params).slug);
  const headers: Record<string, string> = {};
  for (const h of ["content-type", "accept-language", "referer", "origin"]) {
    const v = req.headers.get(h);
    if (v) headers[h] = v;
  }
  const res = await fetch(`${API_URL}/f/${slug}`, {
    method: req.method,
    headers,
    body: req.method === "POST" ? await req.arrayBuffer() : undefined,
    cache: "no-store",
  });
  const out = new NextResponse(await res.arrayBuffer(), { status: res.status });
  for (const h of ["content-type", "content-security-policy"]) {
    const v = res.headers.get(h);
    if (v) out.headers.set(h, v);
  }
  return out;
}

type Ctx = { params: Promise<{ slug: string }> };
export const GET = (req: NextRequest, { params }: Ctx) => relay(req, params);
export const POST = (req: NextRequest, { params }: Ctx) => relay(req, params);
