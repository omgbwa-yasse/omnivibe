import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Files of module 33 (T12): only these API paths are relayed, the token stays on the server. */
const ALLOWED = [/^attendance\/requests\/[0-9a-f-]{36}\/attachment$/, /^attendance\/export$/];

export async function GET(request: NextRequest) {
  const sp = request.nextUrl.searchParams;
  const path = sp.get("path") ?? "";
  if (!ALLOWED.some((re) => re.test(path))) return new Response("Not found", { status: 404 });
  const query = new URLSearchParams();
  for (const k of ["entity", "as", "from", "to"]) {
    const v = sp.get(k);
    if (v) query.set(k, v);
  }
  return relayFile(`${API_URL}/${path}${query.size ? `?${query}` : ""}`);
}
