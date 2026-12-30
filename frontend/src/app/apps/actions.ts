"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import type { FormState } from "@/components/form";
import { getT } from "@/i18n/server";
import { toFormState } from "@/lib/actions";
import { request } from "@/lib/api";
import { appsText } from "@/lib/apps-text";

type Meta = { name: string; type: string };

/** Only "<module>/<objects>" is accepted from the form, or the objects of one association managed in the portal. */
const ENDPOINT = /^(?:[a-z_]+|associations_portal\/manage\/\d+)\/[a-z-]+$/;

function convert(type: string, raw: FormDataEntryValue | null): unknown {
  if (type === "boolean") return raw === "on" || raw === "true";
  const v = raw === null ? "" : String(raw).trim();
  if (v === "") return ["text", "textarea", "email", "url", "choice"].includes(type) ? "" : null;
  if (type === "json") return JSON.parse(v);
  if (type === "integer") return Number.parseInt(v, 10);
  if (type === "datetime") return new Date(v).toISOString();
  return v; // decimals stay strings: Django parses them exactly
}

function body(form: FormData, meta: Meta[]): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const m of meta) {
    if (m.type !== "boolean" && !form.has(m.name)) continue;
    out[m.name] = convert(m.type, form.get(m.name));
  }
  return out;
}

/** Create (no __id) or update a record, then open its page. */
export async function saveRecord(_prev: FormState, form: FormData): Promise<FormState> {
  const endpoint = String(form.get("__endpoint") ?? "");
  const id = String(form.get("__id") ?? "");
  const back = String(form.get("__base") ?? "/");
  if (!ENDPOINT.test(endpoint)) return { error: "Invalid endpoint" };
  let saved: { id: number };
  try {
    const data = body(form, JSON.parse(String(form.get("__meta") ?? "[]")) as Meta[]);
    if (!id) data.entity_id = Number(form.get("entity_id"));
    saved = id
      ? await request<{ id: number }>("PATCH", `/${endpoint}/${encodeURIComponent(id)}`, data)
      : await request<{ id: number }>("POST", `/${endpoint}`, data);
  } catch (err) {
    if (err instanceof SyntaxError) return { error: err.message, fields: {} };
    return toFormState(err);
  }
  revalidatePath(back);
  if (form.get("__stay") === "1") {
    const { locale } = await getT();
    return { ok: id ? appsText(locale).saved : appsText(locale).created };
  }
  redirect(`${back}/${saved.id}`);
}

/** POST <endpoint>/<id>/<action> with the typed parameters (or a free JSON object). */
export async function runAction(_prev: FormState, form: FormData): Promise<FormState> {
  const endpoint = String(form.get("__endpoint") ?? "");
  const id = String(form.get("__id") ?? "");
  const action = String(form.get("__action") ?? "");
  const page = String(form.get("__page") ?? "/");
  if (!ENDPOINT.test(endpoint) || !/^[a-z-]+$/.test(action)) return { error: "Invalid action" };
  let result: unknown;
  try {
    const data = body(form, JSON.parse(String(form.get("__meta") ?? "[]")) as Meta[]);
    const free = String(form.get("__free") ?? "").trim();
    if (free) Object.assign(data, JSON.parse(free));
    result = await request("POST", `/${endpoint}/${encodeURIComponent(id)}/${action}`, data);
  } catch (err) {
    if (err instanceof SyntaxError) return { error: err.message };
    return toFormState(err);
  }
  revalidatePath(page);
  // An operation may open a screen of the application (editor, viewer…): never an outside address.
  const open = (result as { result?: { open?: unknown } })?.result?.open;
  if (typeof open === "string" && /^\/[a-z]/.test(open)) redirect(open);
  const { locale } = await getT();
  const text = appsText(locale);
  const value = (result as { result?: unknown })?.result;
  if (value === undefined) return { ok: text.done };
  return { ok: `${text.result} : ${typeof value === "string" ? value : JSON.stringify(value, null, 1)}` };
}

export async function deleteRecord(form: FormData): Promise<void> {
  const endpoint = String(form.get("__endpoint") ?? "");
  const id = String(form.get("__id") ?? "");
  const back = String(form.get("__base") ?? "/");
  if (!ENDPOINT.test(endpoint)) return;
  await request("DELETE", `/${endpoint}/${encodeURIComponent(id)}`);
  revalidatePath(back);
  redirect(back);
}

/** Runs one operation on every selected record ( 's grouped actions); refusals are reported per record. */
export async function bulkAction(_prev: FormState, form: FormData): Promise<FormState> {
  const endpoint = String(form.get("__endpoint") ?? "");
  const action = String(form.get("__action") ?? "");
  const page = String(form.get("__page") ?? "/");
  const ids = form
    .getAll("ids")
    .map(String)
    .filter((v) => /^\d+$/.test(v));
  if (!ENDPOINT.test(endpoint) || !/^[a-z-]+$/.test(action)) return { error: "Invalid action" };
  const { locale } = await getT();
  const text = appsText(locale);
  if (!ids.length) return { error: text.bulkChoose };
  const failed: string[] = [];
  let done = 0;
  for (const id of ids.slice(0, 200)) {
    try {
      await request("POST", `/${endpoint}/${id}/${action}`, {});
      done += 1;
    } catch (err) {
      failed.push(`#${id} : ${(await toFormState(err)).error ?? "?"}`);
    }
  }
  revalidatePath(page);
  const summary = `${done} ${text.bulkDone}${failed.length ? `, ${failed.length} ${text.bulkFailed}` : ""}.`;
  return failed.length ? { error: `${summary}\n${failed.slice(0, 10).join("\n")}` } : { ok: summary };
}

/** Internal note in the record's chatter. */
export async function addNote(_prev: FormState, form: FormData): Promise<FormState> {
  const endpoint = String(form.get("__endpoint") ?? "");
  const id = String(form.get("__id") ?? "");
  const page = String(form.get("__page") ?? "/");
  if (!ENDPOINT.test(endpoint) || !/^\d+$/.test(id)) return { error: "Invalid record" };
  try {
    await request("POST", `/${endpoint}/${id}/history`, { text: String(form.get("text") ?? "") });
  } catch (err) {
    return toFormState(err);
  }
  revalidatePath(page);
  const { locale } = await getT();
  return { ok: appsText(locale).noteAdded };
}
