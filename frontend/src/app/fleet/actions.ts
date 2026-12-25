"use server";

import { refresh } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";

/**
 * Module 36 — one server action for every form; Django checks rights, states and rules.
 * Hidden `$path` names the endpoint under /fleet, `$method` the verb (POST by default),
 * `$bools` the checkboxes to send as booleans, `$redirect` names the list (deliveries, rounds, vehicles) whose created item to open.
 * A field `labels.fr` becomes `{labels: {fr}}`; a repeated field (multiple select) becomes a list.
 */
export async function submitFleet(_prev: FormState, form: FormData): Promise<FormState> {
  const path = String(form.get("$path") ?? "");
  if (!/^[a-z0-9/_-]+$/i.test(path)) return { error: "Invalid path." };
  const method = form.get("$method") === "PATCH" ? "PATCH" : "POST";
  const bools = String(form.get("$bools") ?? "")
    .split(",")
    .filter(Boolean);
  const body: Record<string, unknown> = {};
  for (const key of new Set(form.keys())) {
    if (key.startsWith("$")) continue;
    const all = form.getAll(key).map((v) => (typeof v === "string" ? v.trim() : v));
    const value = all.length > 1 || key.endsWith("_ids") ? all.filter((v) => v !== "") : all[0];
    const [head, sub] = key.split(".");
    if (sub) body[head] = { ...((body[head] as Record<string, unknown>) ?? {}), [sub]: value };
    else body[key] = value;
  }
  for (const b of bools) body[b] = form.get(b) === "on" || form.get(b) === "true";
  let id: string | undefined;
  try {
    id = (await request<{ id?: string }>(method, `/fleet/${path}`, body)).id;
  } catch (err) {
    return toFormState(err);
  }
  const target = String(form.get("$redirect") ?? "");
  if (target && id && /^[a-z/-]+$/.test(target)) redirect(`/fleet/${target}/${id}`);
  refresh();
  return { ok: (await getT()).t("fleet.done") };
}

/** Add-on fleet_gps — the driver's phone sends its position (browser geolocation). */
export async function sendPosition(vehicleId: string, latitude: number, longitude: number, speed: number | null) {
  try {
    await request("POST", `/fleet/vehicles/${encodeURIComponent(vehicleId)}/positions`, {
      source: "phone",
      points: [{ latitude, longitude, speed_kmh: speed === null ? null : Math.round(speed * 36) / 10 }],
    });
    return { ok: true as const };
  } catch {
    return { ok: false as const };
  }
}
