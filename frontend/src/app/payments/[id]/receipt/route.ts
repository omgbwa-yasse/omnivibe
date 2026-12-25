import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Receipt (PDF of module 121) of a confirmed payment received — RG09. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/payments/payments/${encodeURIComponent(id)}/receipt`);
}
