import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Add-on dashboards_export: the dashboard as PowerPoint or Excel, with the viewer's rights. */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string; fmt: string }> }) {
  const { id, fmt } = await params;
  const kind = fmt === "xlsx" ? "xlsx" : "pptx";
  return relayFile(`${API_URL}/dashboards_export/${encodeURIComponent(id)}/${kind}`);
}
