import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Files of module 32: payslip PDF, CSV reports and declarations; the token stays on the server. */
const ALLOWED = [
  /^payroll\/payslips\/[0-9a-f-]{36}$/,
  /^payroll\/periods\/[0-9a-f-]{36}\/reports\/[a-z]+$/,
  /^payroll\/declarations\/[0-9a-f-]{36}$/,
  /^payroll_cm_declarations\/annual$/,
];

export async function GET(request: NextRequest) {
  const sp = request.nextUrl.searchParams;
  const path = sp.get("path") ?? "";
  if (!ALLOWED.some((re) => re.test(path))) return new Response("Not found", { status: 404 });
  const as = sp.get("as");
  if (path === "payroll_cm_declarations/annual") {
    // add-on: `as` carries the query (entity, year, format), checked by the API
    const q = new URLSearchParams(as ?? "");
    const keep = new URLSearchParams({ entity: q.get("entity") ?? "", year: q.get("year") ?? "", format: "csv" });
    return relayFile(`${API_URL}/${path}?${keep}`);
  }
  return relayFile(`${API_URL}/${path}${as ? `?as=${encodeURIComponent(as)}` : ""}`);
}
