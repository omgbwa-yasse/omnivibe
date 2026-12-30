"use server";

import { request } from "@/lib/api";
import { homeViewOf } from "@/lib/home-view";

/** Keep the display of the applications page in the account of the person signed in. */
export async function saveHomeView(view: string): Promise<{ ok: boolean }> {
  try {
    await request("PUT", "/config/home-view", { view: homeViewOf(view) });
    return { ok: true };
  } catch {
    return { ok: false };
  }
}
