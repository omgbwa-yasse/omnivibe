import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Signed package (.omnipkg.json) to share or inspect. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/studio/packages/${encodeURIComponent(id)}`);
}
