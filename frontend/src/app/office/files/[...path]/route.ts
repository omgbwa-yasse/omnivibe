import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Pictures, original files and exports of the documents (rights checked by the API). */
export async function GET(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const path = (await params).path.join("/");
  if (!/^\d+\/(original|export\/[a-z]+|assets\/\d+)$/.test(path)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/office/doc/${path}${req.nextUrl.search}`);
}
