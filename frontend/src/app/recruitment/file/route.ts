import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Files of module 34: offer letters, iCalendar, candidate documents and exports, CSV reports. */
const ALLOWED = [
  /^recruitment\/offers\/[0-9a-f-]{36}\/pdf$/,
  /^recruitment\/interviews\/[0-9a-f-]{36}\/ics$/,
  /^recruitment\/documents\/[0-9a-f-]{36}$/,
  /^recruitment\/candidates\/[0-9a-f-]{36}\/export$/,
  /^recruitment\/reports\/[a-z]+$/,
];

export async function GET(request: NextRequest) {
  const sp = request.nextUrl.searchParams;
  const path = sp.get("path") ?? "";
  if (!ALLOWED.some((re) => re.test(path))) return new Response("Not found", { status: 404 });
  const q = new URLSearchParams();
  for (const k of ["as", "entity", "start", "end"]) {
    const v = sp.get(k);
    if (v) q.set(k, v);
  }
  return relayFile(`${API_URL}/${path}${q.size ? `?${q}` : ""}`);
}
