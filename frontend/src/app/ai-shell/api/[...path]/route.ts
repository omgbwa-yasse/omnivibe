import { NextResponse, type NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** Server relay of the AI console: the browser never holds the session token. Only the console routes pass. */
const GET_PATHS = /^(complete|tokens|journal)$/;
const POST_PATHS = /^(run|new-token|pending\/\d+\/decide|tokens\/\d+\/revoke)$/;

async function relay(req: NextRequest, path: string, method: "GET" | "POST") {
  if (!(method === "GET" ? GET_PATHS : POST_PATHS).test(path)) {
    return NextResponse.json({ message: "Not found" }, { status: 404 });
  }
  const res = await fetch(`${API_URL}/ai_shell/${path}${method === "GET" ? req.nextUrl.search : ""}`, {
    method,
    headers: { ...(await authHeaders()), "Content-Type": "application/json" },
    body: method === "POST" ? await req.text() : undefined,
    cache: "no-store",
  });
  const body = await res.json().catch(() => ({}));
  return NextResponse.json(body, { status: res.status });
}

export async function GET(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  return relay(req, (await params).path.join("/"), "GET");
}

export async function POST(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  return relay(req, (await params).path.join("/"), "POST");
}
