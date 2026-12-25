import { API_URL, authHeaders } from "@/lib/api";

type Ctx = { params: Promise<{ module: string }> };

/**
 * Module 141 — the import form posts here; the body (an archive and its parts, possibly hundreds of MB) is
 * streamed to the API unread, and the API token stays on the server. Left out of src/proxy.ts, whose
 * body limit is 10 MB.
 */
export async function POST(req: Request, { params }: Ctx) {
  const { module } = await params;
  if (!/^[a-z0-9_]+$/.test(module)) return new Response("Not found", { status: 404 });
  const back = new URL(`/settings/${module}/backup`, req.url);
  const res = await fetch(`${API_URL}/backups/${module}/import`, {
    method: "POST",
    // The length is passed on: a WSGI server cannot read a chunked body.
    headers: {
      ...(await authHeaders()),
      "Content-Type": req.headers.get("content-type") ?? "",
      ...(req.headers.get("content-length") ? { "Content-Length": req.headers.get("content-length")! } : {}),
    },
    body: req.body,
    // @ts-expect-error -- Node fetch needs it to stream a request body
    duplex: "half",
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (res.ok && data.id) back.searchParams.set("job", String(data.id));
  else {
    const first = Object.values(data as Record<string, unknown>)[0];
    const msg =
      res.status === 403
        ? "Vous n'avez pas le droit d'importer une sauvegarde de cette application."
        : Array.isArray(first)
          ? String(first[0])
          : String(data.detail ?? "Import impossible.");
    back.searchParams.set("error", msg);
  }
  return Response.redirect(back, 303);
}
