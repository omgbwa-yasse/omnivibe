import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

export async function GET(_req: Request, { params }: { params: Promise<{ token: string; ext: string }> }) {
  const { token, ext } = await params;
  if (!/^[\w-]+$/.test(token) || !/^[a-z]+$/.test(ext)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/office/public/${token}/file/${ext}`);
}
