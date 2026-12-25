import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** R07 — CSV export of the posted entries; the API token stays on the server. */
export async function GET(req: Request) {
  const params = new URL(req.url).searchParams;
  const allowed = new URLSearchParams();
  for (const k of ["entity", "start", "end", "ledger"]) {
    const v = params.get(k);
    if (v) allowed.set(k, v);
  }
  return relayFile(`${API_URL}/accounting/export.csv?${allowed}`);
}
