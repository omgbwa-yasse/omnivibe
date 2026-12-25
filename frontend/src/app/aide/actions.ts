"use server";

import { API_URL } from "@/lib/api";

/** Add-on helpdesk_knowledge_base — public help site (no account). */
export type PublicArticle = {
  id: number;
  slug: string;
  title: string;
  category: string | null;
  excerpt: string;
  body?: string;
};

export async function readHelp(path: string) {
  const res = await fetch(`${API_URL}/helpdesk_kb/public/${path}`, { cache: "no-store" });
  return res.ok ? res.json() : null;
}

export async function vote(entity: number, slug: string, helpful: boolean) {
  await fetch(`${API_URL}/helpdesk_kb/public/${entity}/${slug}/vote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ helpful }),
  });
}
