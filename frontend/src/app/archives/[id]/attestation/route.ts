import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Add-on evidential_archiving: integrity attestation of a document. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/evidential_archiving/documents/${encodeURIComponent(id)}/attestation`);
}
