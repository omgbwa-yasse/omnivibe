"use server";

import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

const API = "/marketing_social_publish";
const text = (form: FormData, key: string) => String(form.get(key) ?? "").trim();

/** The reason given by the server is more useful than « check the fields ». */
async function refusal(err: unknown): Promise<FormState> {
  const state = await toFormState(err);
  const all = Object.values(state.fields ?? {}).flat();
  return all.length ? { ...state, error: all.join(" ") } : state;
}

type Composed = { to_approve: boolean; publications: { network: string; state: string; error: string }[] };

/** Write once, publish now or at a date on every chosen network. */
export async function compose(_prev: FormState, form: FormData): Promise<FormState> {
  const en = (await getT()).locale === "en";
  const now = form.get("when") !== "later";
  let out: Composed;
  try {
    const entity = await currentEntity();
    out = await request<Composed>("POST", `${API}/compose`, {
      entity: entity?.id,
      title: text(form, "title"),
      body: text(form, "body"),
      hashtags: text(form, "hashtags"),
      asset_url: text(form, "asset_url"),
      targets: form.getAll("targets").map(String),
      now,
      ...(now ? {} : { publish_on: text(form, "publish_on"), publish_time: text(form, "publish_time") }),
    });
  } catch (err) {
    return refusal(err);
  }
  revalidatePath("/marketing", "layout");
  if (out.to_approve)
    return {
      ok: en
        ? "Sent for approval. It will be published once approved."
        : "Envoyé en validation. La publication partira une fois validée.",
    };
  const failed = out.publications.filter((p) => p.error);
  if (failed.length)
    return {
      ok: `${en ? "Saved, but not published yet" : "Enregistré, mais pas encore publié"} : ${failed.map((p) => `${p.network} (${p.error})`).join(", ")}. ${en ? "Omni will try again." : "Omni réessaiera."}`,
    };
  return { ok: now ? (en ? "Published." : "Publié.") : en ? "Scheduled." : "Programmé." };
}

const PUBLICATION = ["publish_now", "cancel", "simulate_comment"];
const COMMENT = ["reply", "hide", "unhide", "assign", "close", "reopen", "create_lead"];

export async function publicationOp(_prev: FormState, form: FormData): Promise<FormState> {
  const [id, op] = [Number(form.get("id")), text(form, "op")];
  if (!id || !PUBLICATION.includes(op)) return { error: "?" };
  try {
    const p = await request<{ error?: string }>("POST", `${API}/publications/${id}/${op}`, {});
    revalidatePath("/marketing/social", "layout");
    return op === "publish_now" && p.error ? { error: p.error } : {};
  } catch (err) {
    return refusal(err);
  }
}

export async function commentOp(_prev: FormState, form: FormData): Promise<FormState> {
  const [id, op] = [Number(form.get("id")), text(form, "op")];
  if (!id || !COMMENT.includes(op)) return { error: "?" };
  const body =
    op === "reply"
      ? { text: text(form, "text") }
      : op === "assign"
        ? { user_id: Number(form.get("user_id") || 0) }
        : op === "create_lead"
          ? { contact: text(form, "contact") }
          : {};
  try {
    await request("POST", `${API}/comments/${id}/${op}`, body);
  } catch (err) {
    return refusal(err);
  }
  revalidatePath("/marketing/social", "layout");
  return { ok: op };
}

export async function refreshComments(): Promise<FormState> {
  const en = (await getT()).locale === "en";
  try {
    const entity = await currentEntity();
    const out = await request<{ new: number; errors: string[] }>("POST", `${API}/refresh`, { entity: entity?.id });
    revalidatePath("/marketing/social", "layout");
    if (out.errors.length) return { error: out.errors.join(" ") };
    if (!out.new) return { ok: en ? "No new comment." : "Aucun nouveau commentaire." };
    const s = out.new > 1;
    return {
      ok: en
        ? `${out.new} new comment${s ? "s" : ""}.`
        : `${out.new} ${s ? "nouveaux commentaires" : "nouveau commentaire"}.`,
    };
  } catch (err) {
    return refusal(err);
  }
}
