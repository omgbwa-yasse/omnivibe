"use server";

import { refresh } from "next/cache";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

export type SmsRow = {
  id: number;
  channel: "sms" | "whatsapp";
  phone: string;
  body: string;
  status: "queued" | "sent" | "failed";
  status_label: string;
  provider: string;
  error: string;
  source: string;
  recipient: string;
  created_at: string;
};
export type SmsOutbox = {
  admin: boolean;
  me: { channel: "none" | "sms" | "whatsapp"; phone: string; provider: string };
  results: SmsRow[];
};

export async function smsOutbox(entity: number, all: boolean): Promise<SmsOutbox> {
  return request("GET", `/notifications_sms_whatsapp/messages?entity=${entity}${all ? "&all=1" : ""}`);
}

export async function savePreferences(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/notifications_sms_whatsapp/preferences", {
      entity: Number(form.get("entity")),
      channel: String(form.get("channel") ?? "none"),
      phone: String(form.get("phone") ?? ""),
    });
  } catch (error) {
    return toFormState(error);
  }
  refresh();
  return { ok: "Préférences enregistrées." };
}

export async function sendTest(_prev: FormState, form: FormData): Promise<FormState> {
  try {
    await request("POST", "/notifications_sms_whatsapp/test", { entity: Number(form.get("entity")) });
  } catch (error) {
    return toFormState(error);
  }
  refresh();
  return { ok: "Message de test envoyé." };
}
