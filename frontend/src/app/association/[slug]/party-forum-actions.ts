"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

const BASE = /^\/association\/[a-z0-9-]+\/party_forum$/;

export async function createTopic(_prev: FormState, form: FormData): Promise<FormState> {
  const base = String(form.get("base") ?? "");
  if (!BASE.test(base)) return { error: "Invalid address" };
  let topic: { id: number };
  try {
    topic = await request<{ id: number }>("POST", "/associations_party_forum/topics/create", {
      entity: Number(form.get("entity")),
      party: Number(form.get("party")),
      title: String(form.get("title") ?? ""),
      body: String(form.get("body") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  redirect(`${base}?topic=${topic.id}`);
}

export async function reply(_prev: FormState, form: FormData): Promise<FormState> {
  const base = String(form.get("base") ?? "");
  const topic = String(form.get("topic") ?? "");
  if (!BASE.test(base) || !/^\d+$/.test(topic)) return { error: "Invalid address" };
  try {
    await request("POST", `/associations_party_forum/topics/${topic}/messages`, {
      body: String(form.get("body") ?? "").trim(),
    });
  } catch (err) {
    return toFormState(err);
  }
  revalidatePath(base);
  return {};
}
