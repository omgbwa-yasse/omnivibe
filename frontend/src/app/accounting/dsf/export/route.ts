import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Add-on accounting_dsf_cm: CSV of the DSF package of one fiscal year; the API token stays on the server. */
export async function GET(req: Request) {
  const year = new URL(req.url).searchParams.get("year") ?? "";
  if (!/^[0-9a-f-]{36}$/.test(year)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/accounting_dsf_cm/years/${year}/export`);
}
