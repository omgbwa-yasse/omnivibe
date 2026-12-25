import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Dashboard as a PDF (F11), with the viewer's rights. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/dashboards/boards/${encodeURIComponent(id)}/pdf`);
}
