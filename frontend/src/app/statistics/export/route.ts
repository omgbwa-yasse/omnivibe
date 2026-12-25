import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** CSV / Excel export of the Statistics app; the API token stays on the server. */
export async function GET(req: Request) {
  const params = new URL(req.url).searchParams;
  const mod = params.get("module") ?? "";
  const res = params.get("res") ?? "";
  if (!/^[a-z_]+$/.test(mod) || !/^[a-z0-9-]+$/.test(res)) return new Response("Not found", { status: 404 });
  const allowed = new URLSearchParams();
  for (const [k, v] of params) {
    if (k === "module" || k === "res" || !v) continue;
    if (k === "format" && v !== "csv" && v !== "xlsx") continue;
    if (/^[a-z0-9_]+$/.test(k)) allowed.append(k, v);
  }
  return relayFile(`${API_URL}/statistics/${mod}/${res}?${allowed}`);
}
