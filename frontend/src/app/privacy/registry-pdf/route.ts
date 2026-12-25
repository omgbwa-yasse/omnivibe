import { cookies } from "next/headers";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Register of processing activities (R01) as a printable PDF. */
export async function GET() {
  const entity = (await cookies()).get("omni_entity")?.value ?? "";
  return relayFile(`${API_URL}/privacy/reports/registry.pdf?entity=${encodeURIComponent(entity)}`);
}
