import { API_URL } from "@/lib/api";

type Ctx = { params: Promise<{ token: string; which: string }> };

/** Add-on documents_sign — the signer reads the PDF (and the certificate once signed); no Omni account. */
export async function GET(req: Request, { params }: Ctx) {
  const { token, which } = await params;
  if (!/^[0-9a-f-]{36}$/i.test(token) || !["original", "certificate"].includes(which)) {
    return new Response("Introuvable", { status: 404 });
  }
  const dl = new URL(req.url).searchParams.get("download") ? "?download=1" : "";
  const res = await fetch(`${API_URL}/sign/${token}/file/${which}${dl}`, { cache: "no-store" });
  if (!res.ok || !res.body) return new Response("Introuvable", { status: 404 });
  const headers = new Headers({ "cache-control": "private, no-store" });
  for (const h of ["content-type", "content-length", "content-disposition"]) {
    const v = res.headers.get(h);
    if (v) headers.set(h, v);
  }
  return new Response(res.body, { headers });
}
