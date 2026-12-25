import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

type Ctx = { params: Promise<{ id: string }> };

/** Add-on freight_customs_edi — the XML message of a declaration; the API checks the rights. */
export async function GET(_req: Request, { params }: Ctx) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/freight_customs_edi/declarations/${id}/message.xml`);
}
