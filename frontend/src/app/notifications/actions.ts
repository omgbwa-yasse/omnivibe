"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import { request } from "@/lib/api";

/** A03 — mark one notification as read, then open its object. */
export async function openNotification(form: FormData) {
  const id = String(form.get("id") ?? "");
  const link = String(form.get("link") ?? "");
  await request("POST", `/notifications/${encodeURIComponent(id)}/read`);
  redirect(link.startsWith("/") ? link : "/notifications");
}

/** A04. */
export async function readAll() {
  await request("POST", "/notifications/read-all");
  refresh();
}
