import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

type Ctx = { params: Promise<{ id: string }> };

/** Add-on ai_skills — a Word or Excel file made by the assistant; only its owner gets it (checked by the API). */
export async function GET(_req: Request, { params }: Ctx) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/ai_skills/files/${id}`);
}
