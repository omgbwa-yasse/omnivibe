import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Own payslip PDF (add-on payroll_portal); the API checks it belongs to the signed-in employee. */
export async function GET(request: NextRequest) {
  const id = request.nextUrl.searchParams.get("id") ?? "";
  if (!/^[0-9a-f-]{36}$/.test(id)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/payroll_portal/me/payslips/${id}/pdf`);
}
