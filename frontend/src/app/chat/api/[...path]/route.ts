import { NextResponse, type NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** Server relay of the chat screen: the browser never holds the token. Only the chat routes are forwarded. */
const GET_PATHS = new Set(["feed", "browse", "people", "me/presence"]);
const POST_PATHS = new Set(["post", "open", "me/presence"]);
const ACTION = /^(channels|messages)\/\d+\/(join|leave|mute|mark-read|react|pin|delete-message|save-message)$/;

async function relay(req: NextRequest, path: string, method: "GET" | "POST") {
  const allowed = method === "GET" ? GET_PATHS.has(path) : POST_PATHS.has(path) || ACTION.test(path);
  if (!allowed) return NextResponse.json({ message: "Not found" }, { status: 404 });
  const res = await fetch(`${API_URL}/chat/${path}${method === "GET" ? req.nextUrl.search : ""}`, {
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
