"use server";

import { redirect } from "next/navigation";

import { request } from "@/lib/api";
import { currentEntity } from "@/lib/entity";

/** Link the outside calendar: the demo is active at once; Google / Outlook send the user to their consent page. */
export async function connectCalendar(): Promise<void> {
  const entity = await currentEntity();
  if (!entity) redirect("/calendar/sync?error=entite");
  let url = "";
  try {
    const r = await request<{ active: boolean; url?: string }>("POST", "/calendar_sync/connect", { entity: entity.id });
    url = r.url ?? "";
  } catch {
    redirect("/calendar/sync?error=connexion");
  }
  if (url.startsWith("https://accounts.google.com/") || url.startsWith("https://login.microsoftonline.com/")) {
    redirect(url);
  }
  redirect("/calendar/sync?connected=1");
}
