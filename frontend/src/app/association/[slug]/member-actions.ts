"use server";

import { revalidatePath } from "next/cache";

import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

const PATHS = {
  activity: "activities/participate",
  meeting: "meetings/rsvp",
  mission: "volunteers/apply",
  vote: "elections/vote",
  profile: "profile",
  aid: "aids",
  pledge: "dues/engage",
} as const;

/** What a member does in the portal, saved by Django for the member linked to the signed-in person. */
export async function memberAction(
  kind: keyof typeof PATHS,
  member: number,
  data: Record<string, unknown>,
): Promise<{ error?: string; field?: string }> {
  if (!Object.hasOwn(PATHS, kind) || !Number.isInteger(member)) return { error: "Invalid action" };
  try {
    await request("POST", `/associations_portal/${PATHS[kind]}`, { ...data, member_id: member });
  } catch (error) {
    const state = await toFormState(error);
    const [field, messages] = Object.entries(state?.fields ?? {})[0] ?? [];
    return { error: (messages?.[0] ?? state?.error ?? "").replace(/^\[\w+\] /, ""), field };
  }
  revalidatePath("/association/[slug]", "page");
  revalidatePath("/member/association");
  return {};
}
