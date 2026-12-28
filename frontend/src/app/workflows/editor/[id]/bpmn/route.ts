import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return relayFile(`${API_URL}/workflows_visual_editor/definitions/${encodeURIComponent(id)}/bpmn`);
}
