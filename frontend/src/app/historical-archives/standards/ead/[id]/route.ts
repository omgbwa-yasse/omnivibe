import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** EAD 2002 export of a unit and its descendants (add-on historical_archives_ead). */
export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/historical_archives_ead/units/${id}/ead`);
}
