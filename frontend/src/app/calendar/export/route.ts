import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";

import { relayIcs as relay } from "@/lib/ics-relay";

/** F11.2 — export of the displayed period. */
export async function GET(request: NextRequest) {
  const q = new URLSearchParams();
  for (const k of ["entity", "start", "end"]) {
    const v = request.nextUrl.searchParams.get(k);
    if (v) q.set(k, v);
  }
  return relay(`${API_URL}/calendar/events/export?${q}`);
}
