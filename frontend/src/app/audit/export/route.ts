import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** F01.2 — CSV export of the journal; the API token stays on the server. */
export async function GET(req: Request) {
  const params = new URL(req.url).searchParams;
  const allowed = new URLSearchParams();
  for (const k of ["entity", "action", "actor", "object_type", "object_id", "q", "from", "to"]) {
    const v = params.get(k);
    if (v) allowed.set(k, v);
  }
  return relayFile(`${API_URL}/audit/logs.csv?${allowed}`);
}
