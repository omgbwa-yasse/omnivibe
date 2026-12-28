import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { relayFile } from "@/lib/file-relay";

/** Add-on bulk_scanning: the separator sheet to print (optional title of the next document). */
export async function GET(request: NextRequest) {
  const title = request.nextUrl.searchParams.get("titre") ?? "";
  return relayFile(`${API_URL}/bulk_scanning/separator?titre=${encodeURIComponent(title)}`);
}
