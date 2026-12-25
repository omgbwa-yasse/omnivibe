import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Invoice PDF (module 121 letterhead of the operator). */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/billing/invoices/${encodeURIComponent(id)}/pdf`);
}
