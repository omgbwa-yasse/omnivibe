import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Files of module 129: certificates, attendance sheets, iCalendar, CSV reports; the token stays on the server. */
const ALLOWED = [
  /^training\/certificates\/[0-9a-f-]{36}$/,
  /^training\/sessions\/[0-9a-f-]{36}$/,
  /^training\/reports\/[a-z]+$/,
];

export async function GET(request: NextRequest) {
  const sp = request.nextUrl.searchParams;
  const path = sp.get("path") ?? "";
  if (!ALLOWED.some((re) => re.test(path))) return new Response("Not found", { status: 404 });
  const q = new URLSearchParams();
  for (const k of ["as", "entity", "year"]) {
    const v = sp.get(k);
    if (v) q.set(k, v);
  }
  return relayFile(`${API_URL}/${path}${q.size ? `?${q}` : ""}`);
}
