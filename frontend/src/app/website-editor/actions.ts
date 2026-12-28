"use server";

import { request } from "@/lib/api";

export type Block = { id: string; type: string; data: Record<string, unknown>; style?: Record<string, unknown> };
export type PageRow = {
  id: number;
  site_id: number;
  title: string;
  path: string;
  status: string;
  version: number;
  language: string;
  blocks: Block[];
};
export type BlockType = { type: string; label: string; category: string; addon: string; description: string };
type Result = { ok: true; data: unknown } | { ok: false; error: string };

function message(err: unknown): string {
  const e = err as { message?: string; data?: { errors?: Record<string, string[]>; message?: string } };
  const errors = e?.data?.errors;
  if (errors) return Object.values(errors).flat().join(" ");
  return e?.data?.message || e?.message || "Erreur";
}

/** Reads the draft of a page (blocks with their ids) — the editor refreshes it after every change. */
export async function loadPage(id: number): Promise<PageRow> {
  return request<PageRow>("GET", `/website/pages/${id}`);
}

/** A block operation of module 130 (add_block, update_block, move_block, remove_block, undo…) or a transition. */
export async function pageAction(id: number, action: string, body: Record<string, unknown> = {}): Promise<Result> {
  try {
    return { ok: true, data: await request("POST", `/website/pages/${id}/${action}`, body) };
  } catch (err) {
    return { ok: false, error: message(err) };
  }
}

export async function previewToken(siteId: number): Promise<string> {
  const r = await request<{ result?: { token: string }; token?: string }>("POST", `/website/sites/${siteId}/preview_link`, {});
  return (r.result?.token ?? r.token) as string;
}
