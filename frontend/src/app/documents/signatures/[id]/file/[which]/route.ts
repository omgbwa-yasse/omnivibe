import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

type Ctx = { params: Promise<{ id: string; which: string }> };

/** Add-on documents_sign — original, certificate or proof; the API checks the rights, the token stays here. */
export async function GET(req: Request, { params }: Ctx) {
  const { id, which } = await params;
  if (!/^[0-9a-f-]{36}$/i.test(id) || !["original", "certificate", "proof", "qualified"].includes(which)) {
    return new Response("Not found", { status: 404 });
  }
  const dl = new URL(req.url).searchParams.get("download") ? "?download=1" : "";
  if (which === "qualified") return relayFile(`${API_URL}/documents_sign_qualified/requests/${id}/signed.pdf`);
  return relayFile(`${API_URL}/documents_sign/requests/${id}/file/${which}${dl}`);
}
