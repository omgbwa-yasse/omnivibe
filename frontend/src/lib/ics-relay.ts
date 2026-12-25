import { authHeaders } from "@/lib/api";

/** Streams an .ics answer of the API to the browser (the token stays on the server). */
export async function relayIcs(url: string): Promise<Response> {
  const res = await fetch(url, { headers: await authHeaders(), cache: "no-store" });
  if (!res.ok) {
    return new Response(res.status === 422 ? "Export disabled" : "Not found", {
      status: res.status === 422 ? 403 : 404,
    });
  }
  const headers = new Headers({
    "Content-Type": "text/calendar; charset=utf-8",
    "Cache-Control": "private, no-store",
    "X-Content-Type-Options": "nosniff",
  });
  const disposition = res.headers.get("content-disposition");
  if (disposition) headers.set("Content-Disposition", disposition);
  return new Response(await res.text(), { status: 200, headers });
}
