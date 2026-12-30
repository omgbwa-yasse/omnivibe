import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

export async function GET(_req: Request, { params }: { params: Promise<{ token: string; id: string }> }) {
  const { token, id } = await params;
  if (!/^[\w-]+$/.test(token) || !/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/office/public/${token}/assets/${id}`);
}
