import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Attachment of an incident, hazard or inspection, served by Django after its rights check (T12, RG20). */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/ohs/attachments/${encodeURIComponent(id)}`);
}
