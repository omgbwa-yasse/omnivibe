"use server";

import { revalidatePath } from "next/cache";

import { upload } from "@/lib/api";

export type CamtResult = { error?: string; ok?: string };

/** Upload a CAMT.053 statement to a bank account (add-on treasury_bank_feeds). */
export async function uploadCamt(_prev: CamtResult, form: FormData): Promise<CamtResult> {
  const account = String(form.get("account") ?? "");
  const file = form.get("file");
  if (!/^[0-9a-f-]{36}$/i.test(account) || !(file instanceof File) || file.size === 0) {
    return { error: "Choisissez un fichier CAMT.053." };
  }
  const body = new FormData();
  body.set("file", file);
  try {
    const r = await upload<{ new: number; duplicates: number; matched: number; created: number }>(
      `/treasury_bank_feeds/accounts/${account}/camt`,
      body,
    );
    revalidatePath("/treasury/bank-feeds");
    return {
      ok: `${r.new} opération(s) importée(s), ${r.duplicates} déjà connue(s), ${r.matched + r.created} rapprochée(s).`,
    };
  } catch (err) {
    const e = err as { message?: string; body?: { message?: string } };
    return { error: e?.body?.message ?? e?.message ?? "Erreur" };
  }
}
