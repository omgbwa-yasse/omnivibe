import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Pictures, original files and exports of the documents (rights checked by the API). */
export async function GET(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const path = (await params).path.join("/");
  if (!/^\d+\/(original|thumb|export\/[a-z]+|assets\/\d+)$/.test(path))
    return new Response("Not found", { status: 404 });
  const res = await relayFile(`${API_URL}/office/doc/${path}${req.nextUrl.search}`);
  // The address of a thumbnail changes with its document: the browser may keep the picture.
  if (res.ok && path.endsWith("/thumb")) res.headers.set("Cache-Control", "private, max-age=604800");
  return res;
}
