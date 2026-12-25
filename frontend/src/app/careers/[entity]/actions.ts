"use server";

import { API_URL } from "@/lib/api";

/** Add-on recruitment_job_boards — public careers page. No Omni account. */
export type Job = {
  number: string;
  title: string;
  location: string;
  contract: string;
  unit: string;
  salary: string;
  deadline: string | null;
  published_at: string | null;
  description?: string;
  profile?: string;
};
export type Careers = { entity: string; intro: string; jobs: Job[] };
export type JobPage = { entity: string; job: Job; privacy: string; extensions: string; max_mb: number };
export type ApplyResult = { error?: string; ok?: string };

const ok = (s: string) => /^[\w./-]+$/.test(s);
const base = (entity: number) => `${API_URL}/recruitment_job_boards/public/${entity}`;

export async function readCareers(entity: number): Promise<Careers | null> {
  if (!Number.isInteger(entity)) return null;
  const r = await fetch(base(entity), { cache: "no-store", headers: { "Accept-Language": "fr" } });
  return r.ok ? r.json() : null;
}

export async function readJob(entity: number, number: string): Promise<JobPage | null> {
  if (!Number.isInteger(entity) || !ok(number)) return null;
  const r = await fetch(`${base(entity)}/${encodeURIComponent(number)}`, { cache: "no-store" });
  return r.ok ? r.json() : null;
}

export async function applyJob(_prev: ApplyResult, form: FormData): Promise<ApplyResult> {
  const entity = Number(form.get("$entity"));
  const number = String(form.get("$number") ?? "");
  if (!Number.isInteger(entity) || !ok(number)) return { error: "Offre inconnue." };
  const body = new FormData();
  for (const k of ["last_name", "first_names", "email", "phone", "city", "consent", "source", "website"]) {
    const v = form.get(k);
    if (typeof v === "string") body.set(k, v);
  }
  const cv = form.get("cv");
  if (cv instanceof File && cv.size > 0) body.set("cv", cv);
  const r = await fetch(`${base(entity)}/${encodeURIComponent(number)}`, { method: "POST", body, cache: "no-store" });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) return { error: data.message ?? "Candidature refusée." };
  return { ok: `Candidature reçue (référence ${data.reference}). Le recruteur vous recontactera.` };
}
