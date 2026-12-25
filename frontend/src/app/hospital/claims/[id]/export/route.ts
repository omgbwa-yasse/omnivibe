import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Add-on hospital_insurance_billing: CSV of one claim form; the API token stays on the server. */
export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/hospital_insurance_billing/claims/${id}/export`);
}
