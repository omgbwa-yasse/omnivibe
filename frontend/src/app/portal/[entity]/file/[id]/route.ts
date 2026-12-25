import { API_URL } from "@/lib/api";

/** Streams a file of a visible unit from the public API (the API checks visibility and download rights). */
export async function GET(request: Request, { params }: { params: Promise<{ entity: string; id: string }> }) {
  const { entity, id } = await params;
  const download = new URL(request.url).searchParams.get("download") ? "?download=1" : "";
  const res = await fetch(`${API_URL}/portal/${entity}/files/${id}${download}`, { cache: "no-store" });
  if (!res.ok) return new Response("Introuvable", { status: res.status });
  const headers = new Headers();
  for (const h of ["content-type", "content-disposition", "content-length"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  headers.set("x-content-type-options", "nosniff");
  return new Response(res.body, { status: 200, headers });
}
