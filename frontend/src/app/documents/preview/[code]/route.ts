import type { NextRequest } from "next/server";

import { API_URL } from "@/lib/api";
import { currentEntity } from "@/lib/entity";
import { relayFile } from "@/lib/file-relay";

async function preview(code: string, body: Record<string, string>) {
  const entity = await currentEntity();
  if (!entity) return new Response("Not found", { status: 404 });
  return relayFile(`${API_URL}/documents/templates/${encodeURIComponent(code)}/preview?entity=${entity.id}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

/** Saved version of the template, filled with sample values. */
export async function GET(_request: NextRequest, { params }: { params: Promise<{ code: string }> }) {
  return preview((await params).code, {});
}

/** Draft being edited (form posted with formTarget="_blank"). */
export async function POST(request: NextRequest, { params }: { params: Promise<{ code: string }> }) {
  const form = await request.formData();
  return preview((await params).code, {
    subject: String(form.get("subject") ?? ""),
    body: String(form.get("body") ?? ""),
  });
}
