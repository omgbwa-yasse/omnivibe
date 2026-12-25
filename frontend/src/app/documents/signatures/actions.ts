"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { toFormState } from "@/lib/actions";
import { API_URL, authHeaders, request } from "@/lib/api";

/** Add-on documents_sign — staff side. */
export type SignerRow = {
  id: number;
  name: string;
  email: string;
  phone: string;
  order: number;
  status: "pending" | "signed" | "declined";
  status_label: string;
  viewed_at: string | null;
  signed_at: string | null;
  declined_reason: string;
  ip: string;
  evidence_sha256: string;
  url: string;
};
export type SignRequest = {
  id: string;
  title: string;
  message: string;
  status: "pending" | "signed" | "declined" | "expired" | "cancelled";
  status_label: string;
  original_name: string;
  original_sha256: string;
  created_at: string;
  expires_at: string;
  completed_at: string | null;
  created_by: string;
  has_certificate: boolean;
  signers: SignerRow[];
};

export async function signRequests(entity: number): Promise<SignRequest[]> {
  return request("GET", `/documents_sign/requests?entity=${entity}`);
}

export async function signRequest(id: string): Promise<SignRequest> {
  return request("GET", `/documents_sign/requests/${encodeURIComponent(id)}`);
}

export async function createSignRequest(_prev: FormState, form: FormData): Promise<FormState> {
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) return { error: "Choisissez le PDF à faire signer." };
  const names = form.getAll("signer_name").map(String);
  const emails = form.getAll("signer_email").map(String);
  const phones = form.getAll("signer_phone").map(String);
  const signers = names.map((name, i) => ({ name, email: emails[i] ?? "", phone: phones[i] ?? "" }));
  const body = new FormData();
  body.set("entity", String(form.get("entity")));
  body.set("title", String(form.get("title") ?? ""));
  body.set("message", String(form.get("message") ?? ""));
  body.set("signers", JSON.stringify(signers));
  body.set("file", file, file.name);
  const res = await fetch(`${API_URL}/documents_sign/requests`, {
    method: "POST",
    headers: await authHeaders(),
    body,
    cache: "no-store",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 403) return { error: "Vous n'avez pas le droit d'envoyer un document à signer." };
    const fields = data as Record<string, string[]>;
    const first = Object.values(fields)[0];
    return { error: Array.isArray(first) ? String(first[0]) : "Envoi impossible.", fields };
  }
  redirect(`/documents/signatures/${data.id}`);
}

export async function signAction(form: FormData) {
  const id = String(form.get("id"));
  const action = String(form.get("action"));
  if (!["cancel", "remind"].includes(action)) return;
  try {
    await request("POST", `/documents_sign/requests/${encodeURIComponent(id)}/${action}`);
  } catch (error) {
    await toFormState(error);
  }
  refresh();
}
