import { cookies } from "next/headers";
import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";

/** Add-on portal — streams one of the contact's files (the backend checks the record is theirs). */
export async function GET(req: NextRequest, { params }: { params: Promise<{ entity: string }> }) {
  const entity = Number((await params).entity);
  const q = req.nextUrl.searchParams;
  const [kind, pk, field] = [q.get("kind") ?? "", q.get("id") ?? "", q.get("field") ?? ""];
  const key = (await cookies()).get(`omni_portal_${entity}`)?.value ?? "";
  if (!Number.isInteger(entity) || !key || ![kind, pk, field].every((v) => /^[\w.-]+$/.test(v))) {
    return new Response("Introuvable", { status: 404 });
  }
  const res = await fetch(
    `${API_URL}/client_portal/${entity}/file/${kind}/${pk}/${field}${q.get("download") ? "?download=1" : ""}`,
    { headers: { "X-Portal-Session": key }, cache: "no-store" },
  );
  if (!res.ok || !res.body) return new Response("Introuvable", { status: res.status === 401 ? 401 : 404 });
  const headers = new Headers();
  for (const h of ["content-type", "content-length", "content-disposition"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  headers.set("cache-control", "private, no-store");
  return new Response(res.body, { headers });
}
