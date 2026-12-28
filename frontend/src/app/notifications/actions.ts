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

/** Add-on notifications_push: keep or drop this device's Web Push subscription. */
export async function savePushSubscription(subscription: unknown) {
  await request("POST", "/notifications_push/subscription", subscription);
}

export async function dropPushSubscription(endpoint: string) {
  await request("DELETE", "/notifications_push/subscription", { endpoint });
}

export async function testPush() {
  return request<{ sent: number }>("POST", "/notifications_push/test");
}
