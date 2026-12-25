import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** A page of the viewer (staff): the API checks the right and the access rule. */
export async function GET(request: Request, { params }: { params: Promise<{ unit: string; id: string }> }) {
  const { unit, id } = await params;
  if (!/^\d+$/.test(unit) || !/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  const w = new URL(request.url).searchParams.get("w");
  const q = w && /^\d{2,4}$/.test(w) ? `?w=${w}` : "";
  return relayFile(`${API_URL}/historical_archives_viewer/units/${unit}/files/${id}${q}`);
}
