import { API_URL } from "@/lib/api";

/** A page of the public viewer: the API checks that the unit is visible on the portal. */
export async function GET(request: Request, { params }: { params: Promise<{ entity: string; unit: string; id: string }> }) {
  const { entity, unit, id } = await params;
  if (![entity, unit, id].every((x) => /^\d+$/.test(x))) return new Response("Introuvable", { status: 404 });
  const w = new URL(request.url).searchParams.get("w");
  const q = w && /^\d{2,4}$/.test(w) ? `?w=${w}` : "";
  const fwd = request.headers.get("x-forwarded-for") ?? "";
  const res = await fetch(`${API_URL}/historical_archives_viewer/public/${entity}/units/${unit}/files/${id}${q}`, {
    cache: "no-store",
    headers: fwd ? { "X-Forwarded-For": fwd } : {},
  });
  if (!res.ok) return new Response("Introuvable", { status: res.status === 429 ? 429 : 404 });
  const headers = new Headers();
  for (const h of ["content-type", "content-disposition", "content-length"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  headers.set("x-content-type-options", "nosniff");
  headers.set("cache-control", "private, max-age=300");
  return new Response(res.body, { status: 200, headers });
}
