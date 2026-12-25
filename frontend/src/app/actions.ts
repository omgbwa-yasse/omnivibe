"use server";

import { refresh } from "next/cache";
import { cookies } from "next/headers";

import { ENTITY_COOKIE } from "@/lib/entity";

export async function selectEntity(form: FormData) {
  const id = Number(form.get("entity"));
  if (!Number.isInteger(id) || id <= 0) return;
  (await cookies()).set(ENTITY_COOKIE, String(id), {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 365,
  });
  refresh();
}
