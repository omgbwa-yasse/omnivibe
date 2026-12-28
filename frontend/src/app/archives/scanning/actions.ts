"use server";

import { refresh } from "next/cache";

import { upload } from "@/lib/api";

export type ScanResult = { filed: { document: string; title: string; pages: number }[]; pages: number; documents: number; errors: { file: string; document: string; error: string }[] };

/** Add-on bulk_scanning: send the scanner's files of a batch. */
export async function sendScans(batchId: string, form: FormData): Promise<ScanResult | { message: string }> {
  try {
    const r = await upload<ScanResult>(`/bulk_scanning/batches/${encodeURIComponent(batchId)}/files`, form);
    refresh();
    return r;
  } catch (e) {
    return { message: e instanceof Error ? e.message : "Envoi impossible" };
  }
}
