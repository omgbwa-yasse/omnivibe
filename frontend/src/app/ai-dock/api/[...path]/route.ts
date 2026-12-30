import { NextResponse, type NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** Server relay of the AI side panel: the browser never holds the token. Only the assistant routes pass. */
const PATHS: Record<string, RegExp> = {
  GET: /^(conversations|conversations\/\d+|memories|mentions|voice)$/,
  POST: /^(run|conversations|conversations\/\d+\/(messages|close)|tool-calls\/\d+\/decide)$/,
  PATCH: /^conversations\/\d+$/,
  DELETE: /^(conversations\/\d+|memories\/\d+)$/,
};

async function relay(req: NextRequest, params: Promise<{ path: string[] }>) {
  const path = (await params).path.join("/");
  const method = req.method;
  if (!PATHS[method]?.test(path)) return NextResponse.json({ message: "Not found" }, { status: 404 });
  const res = await fetch(`${API_URL}/ai/${path}${method === "GET" ? req.nextUrl.search : ""}`, {
    method,
    headers: { ...(await authHeaders()), "Content-Type": "application/json" },
    body: method === "POST" || method === "PATCH" ? await req.text() : undefined,
    cache: "no-store",
  });
  if (res.status === 204) return new NextResponse(null, { status: 204 });
  const body = await res.json().catch(() => ({}));
  return NextResponse.json(body, { status: res.status });
}

type Ctx = { params: Promise<{ path: string[] }> };
export const GET = (req: NextRequest, { params }: Ctx) => relay(req, params);
export const POST = (req: NextRequest, { params }: Ctx) => relay(req, params);
export const PATCH = (req: NextRequest, { params }: Ctx) => relay(req, params);
export const DELETE = (req: NextRequest, { params }: Ctx) => relay(req, params);
