"use server";

import { refresh } from "next/cache";

import { request } from "@/lib/api";
import { iconStyleOf } from "@/lib/icon-style";

/** Set the platform icon style (Django refuses anyone but a super administrator). */
export async function saveIconStyle(style: string): Promise<{ ok: boolean }> {
  try {
    await request("PUT", "/config/icon-style", { style: iconStyleOf(style) });
  } catch {
    return { ok: false };
  }
  refresh();
  return { ok: true };
}
