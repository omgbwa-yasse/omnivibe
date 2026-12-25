import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Printable work order sheet (PDF of module 121). */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/maintenance/work-orders/${encodeURIComponent(id)}/pdf`);
}
