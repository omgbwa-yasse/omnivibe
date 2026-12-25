import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Acknowledgement of receipt (PDF of module 121) of an incoming mail. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/correspondence/mails/${encodeURIComponent(id)}/receipt`);
}
