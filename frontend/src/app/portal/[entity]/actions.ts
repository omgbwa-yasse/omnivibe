"use server";

import { cookies } from "next/headers";
import { revalidatePath } from "next/cache";

import type { FormState } from "@/components/form";
import { portalCookie, portalFetch, portalMessage } from "@/lib/portal";

const str = (d: FormData, k: string) => String(d.get(k) ?? "").trim();

export async function registerAction(entity: string, _: FormState, d: FormData): Promise<FormState> {
  try {
    await portalFetch(entity, "/register", {
      method: "POST",
      body: {
        email: str(d, "email"),
        password: String(d.get("password") ?? ""),
        full_name: str(d, "full_name"),
        phone: str(d, "phone"),
        category: str(d, "category") || "researcher",
        research_topic: str(d, "research_topic"),
        rules_accepted: d.get("rules_accepted") === "on",
      },
    });
  } catch (e) {
    return portalMessage(e);
  }
  return { ok: "Inscription envoyée. Connectez-vous pour suivre sa validation." };
}

export async function loginAction(entity: string, _: FormState, d: FormData): Promise<FormState> {
  try {
    const r = await portalFetch<{ token: string; expires: string }>(entity, "/login", {
      method: "POST",
      body: { email: str(d, "email"), password: String(d.get("password") ?? "") },
    });
    (await cookies()).set(portalCookie(entity), r.token, {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
      path: `/portal/${entity}`,
      expires: new Date(r.expires),
    });
  } catch (e) {
    return portalMessage(e);
  }
  revalidatePath(`/portal/${entity}`, "layout");
  return { ok: "Connecté." };
}

export async function logoutAction(entity: string): Promise<void> {
  await portalFetch(entity, "/logout", { method: "POST", auth: true }).catch(() => null);
  (await cookies()).delete({ name: portalCookie(entity), path: `/portal/${entity}` });
  revalidatePath(`/portal/${entity}`, "layout");
}

export async function requestAction(entity: string, _: FormState, d: FormData): Promise<FormState> {
  try {
    await portalFetch(entity, "/me/requests", {
      method: "POST",
      auth: true,
      body: {
        unit_id: Number(d.get("unit_id")),
        kind: str(d, "kind") || "reading",
        wanted_on: str(d, "wanted_on") || undefined,
        reason: str(d, "reason"),
        reproduction_type: str(d, "reproduction_type") || undefined,
        pages: Number(d.get("pages") || 1),
      },
    });
  } catch (e) {
    return portalMessage(e);
  }
  revalidatePath(`/portal/${entity}/space`);
  return { ok: "Demande envoyée. Vous la suivez dans votre espace lecteur." };
}

export async function cancelAction(entity: string, id: number): Promise<void> {
  await portalFetch(entity, `/me/requests/${id}/cancel`, { method: "POST", auth: true }).catch(() => null);
  revalidatePath(`/portal/${entity}/space`);
}
