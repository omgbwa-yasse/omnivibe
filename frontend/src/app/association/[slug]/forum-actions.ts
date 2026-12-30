"use server";

import { revalidatePath } from "next/cache";

import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export type ForumReply = { id: number; author: string; mine: boolean; body: string; created_at: string };
export type ForumThread = { open: boolean; data: ForumReply[] };

const url = (topic: number) => {
  if (!Number.isInteger(topic)) throw new Error("Invalid topic");
  return `/associations_forum/topics/${topic}/replies`;
};

export async function forumReplies(topic: number): Promise<ForumThread | { error: string }> {
  try {
    return await request<ForumThread>("GET", url(topic));
  } catch (error) {
    return { error: (await toFormState(error))?.error ?? "" };
  }
}

export async function sendForumReply(topic: number, body: string): Promise<ForumReply | { error: string }> {
  try {
    return await request<ForumReply>("POST", url(topic), { body });
  } catch (error) {
    const state = await toFormState(error);
    return { error: state?.fields?.body?.[0] ?? state?.error ?? "" };
  }
}

/** New topic, written by the member of the signed-in person. */
export async function createForumTopic(
  member: number,
  title: string,
  body: string,
): Promise<{ id: number } | { error: string }> {
  try {
    const topic = await request<{ id: number }>("POST", "/associations_portal/forum-topics", {
      member_id: member,
      title,
      body,
    });
    revalidatePath("/association/[slug]", "page");
    revalidatePath("/member/association");
    return { id: topic.id };
  } catch (error) {
    return { error: (await toFormState(error))?.error ?? "" };
  }
}
