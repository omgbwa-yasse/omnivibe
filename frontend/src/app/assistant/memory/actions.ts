"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/** RG10 — the person adds to, or removes from, their own memory; nobody else can. */
export async function addMemory(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/ai/memories", {
      entity: Number(form.get("entity_id")),
      category: String(form.get("category") ?? ""),
      title: String(form.get("title") ?? ""),
      content: String(form.get("content") ?? ""),
    });
  } catch (err) {
    return toFormState(err);
  }
  refresh();
  return { ok: " " };
}

export async function forgetMemory(form: FormData) {
  await request("DELETE", `/ai/memories/${Number(form.get("memory"))}`);
  refresh();
}
