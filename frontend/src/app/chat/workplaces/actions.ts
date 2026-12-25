"use server";

import { request } from "@/lib/api";

/** Add-on chat_workplaces — the workspace conversations, read and answered from the chat. */
export type WpConversation = {
  id: number;
  name: string;
  kind: "channel" | "group" | "private";
  workplace: { id: number; name: string };
  last: { author: string | null; body: string; at: string } | null;
  unread: number;
};
export type WpMessage = {
  id: number;
  author: string | null;
  mine: boolean;
  body: string;
  created_at: string;
  edited: boolean;
};
export type WpThread = {
  conversation: { id: number; name: string; workplace: string; can_post: boolean };
  messages: WpMessage[];
};

export async function wpConversations(entity: number): Promise<WpConversation[]> {
  return request("GET", `/chat_workplaces/conversations?entity=${entity}`);
}

export async function wpThread(id: number): Promise<WpThread> {
  return request("GET", `/chat_workplaces/conversations/${id}/messages`);
}

export async function wpPost(id: number, body: string): Promise<{ ok: boolean; error?: string }> {
  try {
    await request("POST", `/chat_workplaces/conversations/${id}/messages`, { body });
    return { ok: true };
  } catch (err) {
    const e = err as { message?: string };
    return { ok: false, error: e.message || "Envoi impossible." };
  }
}
