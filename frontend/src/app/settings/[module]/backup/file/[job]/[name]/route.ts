import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

type Ctx = { params: Promise<{ module: string; job: string; name: string }> };

/** Module 141 — download of a backup archive or part; the API checks the rights, the token stays here. */
export async function GET(_req: Request, { params }: Ctx) {
  const { job, name } = await params;
  if (!/^\d+$/.test(job) || !/^[\w.-]+\.zip$/.test(name)) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/backups/jobs/${job}/files/${encodeURIComponent(name)}`);
}
