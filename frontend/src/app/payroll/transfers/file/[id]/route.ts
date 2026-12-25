import { NextResponse, type NextRequest } from "next/server";

import { API_URL, authHeaders } from "@/lib/api";

/** Download of a transfer file (CSV, mobile money CSV or SEPA XML), proxied with the user's token. */
export async function GET(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return NextResponse.json({ message: "Not found" }, { status: 404 });
  const q = req.nextUrl.searchParams;
  const account = /^[0-9a-f-]{36}$/.test(q.get("account") ?? "") ? `&account=${q.get("account")}` : "";
  const format = q.get("format") === "sepa" ? `?format=sepa${account}` : "";
  const res = await fetch(`${API_URL}/payroll_bank_transfer/batches/${id}/file${format}`, {
    headers: await authHeaders(),
    cache: "no-store",
  });
  if (!res.ok) return NextResponse.json(await res.json().catch(() => ({})), { status: res.status });
  return new NextResponse(await res.arrayBuffer(), {
    headers: {
      "Content-Type": res.headers.get("Content-Type") ?? "application/octet-stream",
      "Content-Disposition": res.headers.get("Content-Disposition") ?? "attachment",
    },
  });
}
