import { NextResponse, type NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** Server relay of the office screens: the browser never holds the token. Only the office routes pass. */
const PATHS =
  /^(home|tree|new|archive|upload|people|hand-over|folder(\/\d+(\/shares)?)?|share\/\d+|link\/\d+|doc\/\d+(\/(do\/[a-z-]+|sync|seed|snapshot|versions(\/\d+)?|comments(\/\d+)?|shares|assets))?)$/;

async function relay(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const path = (await params).path.join("/");
  if (!PATHS.test(path)) return NextResponse.json({ message: "Not found" }, { status: 404 });
  const sends = req.method !== "GET" && req.method !== "DELETE";
  try {
    const res = await fetch(`${API_URL}/office/${path}${req.nextUrl.search}`, {
      method: req.method,
      // The content type is kept: a file is sent as multipart, with its boundary.
      headers: { ...(await authHeaders()), "Content-Type": req.headers.get("content-type") ?? "application/json" },
      body: sends ? await req.arrayBuffer() : undefined,
      cache: "no-store",
    });
    const body = await res.json().catch(() => ({}));
    return NextResponse.json(body, { status: res.status });
  } catch {
    return NextResponse.json({ message: "unreachable" }, { status: 503 });
  }
}

export { relay as DELETE, relay as GET, relay as PATCH, relay as POST };
